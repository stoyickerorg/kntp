"""Promote the reviewed bytes. Never rerun Gradle in a credentialed job."""
import base64
import hashlib
import json
import os
import subprocess
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

from candidate import BINARY, GROUP, MAVEN, OUT, RECORD, REPO, require, sha

PORTAL = "https://central.sonatype.com/api/v1/publisher"


def central(endpoint, *args):
    credentials = f"{os.environ['CENTRAL_USER']}:{os.environ['CENTRAL_PASSWORD']}"
    token = base64.b64encode(credentials.encode()).decode()
    return subprocess.check_output(
        ["curl", "-fsS", "--max-time", "180", "-X", "POST", "-H", "@-", *args, PORTAL + endpoint],
        input=f"Authorization: Bearer {token}\n", text=True,
    ).strip()


def sign(work):
    home = work / "gpg"
    home.mkdir(mode=0o700)
    gpg = ["gpg", "--homedir", str(home), "--batch", "--no-tty"]
    subprocess.run(gpg + ["--import"], input=os.environ["SIGNING_KEY"].encode(), check=True)
    fingerprint = os.environ["SIGNING_FINGERPRINT"]
    keys = subprocess.check_output(gpg + ["--with-colons", "--list-secret-keys"], text=True)
    require(f":{fingerprint}:" in keys and len(fingerprint) >= 40, "Unexpected signing key")
    bundle = work / "central.zip"
    with zipfile.ZipFile(OUT / MAVEN) as source, zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as dest:
        require(source.namelist(), "Empty Maven bundle")
        for entry in source.namelist():
            require(entry.startswith(GROUP.replace(".", "/") + "/") and ".." not in entry, "Invalid path")
            data = source.read(entry)
            item = work / "item"
            item.write_bytes(data)
            signature = work / "item.asc"
            subprocess.run(gpg + ["--local-user", fingerprint, "--pinentry-mode", "loopback",
                                   "--passphrase-fd", "0", "--armor", "--detach-sign", str(item)],
                           input=(os.environ["SIGNING_PASSWORD"] + "\n").encode(), check=True)
            subprocess.run(gpg + ["--verify", str(signature), str(item)], check=True)
            dest.writestr(entry, data)
            dest.write(signature, entry + ".asc")
            signature.unlink()
            for algorithm in ("md5", "sha1", "sha256", "sha512"):
                dest.writestr(entry + "." + algorithm, hashlib.new(algorithm, data).hexdigest())
    return bundle


def wait(deployment, name, accepted):
    for _ in range(60):
        status = json.loads(central("/status?id=" + deployment))
        require(status["deploymentName"] == name, "Deployment belongs to another candidate")
        state = status["deploymentState"]
        if state in accepted:
            return state
        require(state in {"PENDING", "VALIDATING", "VALIDATED", "PUBLISHING"}, f"Unexpected Central status {state}")
        time.sleep(10)
    raise TimeoutError("Check the deployment before resuming")


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True).strip()


def github_release(version, source):
    # List includes drafts for the authenticated repository writer.
    releases = json.loads(gh("api", "--paginate", "--slurp", f"repos/{REPO}/releases"))
    matches = [r for page in releases for r in page if r["tag_name"] == version]
    require(len(matches) <= 1, "Ambiguous release")
    if not matches:
        tags = gh("api", f"repos/{REPO}/git/matching-refs/tags/{version}",
                  "--jq", ".[].ref").splitlines()
        require(f"refs/tags/{version}" not in tags, "Tag exists without a release")
        gh("release", "create", version, "--draft", "--target", source, "--title", version,
           "--notes-file", "changelog/" + version)
    release = json.loads(gh("release", "view", version, "--json", "assets,isDraft,targetCommitish"))
    require(release["targetCommitish"] == source, "Release targets another commit")
    assets = {asset["name"]: asset for asset in release["assets"]}
    for file in [OUT / BINARY, RECORD, OUT / "swift.sha256"]:
        if file.name not in assets:
            require(release["isDraft"], "Missing public asset")
            gh("release", "upload", version, str(file))
        else:
            require(assets[file.name]["digest"] == "sha256:" + sha(file), "Asset mismatch")
    if release["isDraft"]:
        gh("release", "edit", version, "--draft=false")
    require(gh("api", f"repos/{REPO}/commits/{version}", "--jq", ".sha") == source, "Tag mismatch")
    with tempfile.TemporaryDirectory() as tmp:
        download = Path(tmp) / BINARY
        subprocess.run(["curl", "-fsSL", "--max-time", "180", "-o", str(download),
                        f"https://github.com/{REPO}/releases/download/{version}/{BINARY}"], check=True)
        require(sha(download) == sha(OUT / BINARY), "Public download mismatch")


def promote():
    metadata = json.loads(RECORD.read_text())
    version = metadata["version"]
    name = "kntp-" + version + "-" + sha(RECORD)
    deployment = os.getenv("DEPLOYMENT")
    if not deployment:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = sign(Path(tmp))
            deployment = central("/upload?publishingType=USER_MANAGED&name=" + name,
                                 "-F", f"bundle=@{bundle}")
    deployment = str(uuid.UUID(deployment))
    print("Central deployment", deployment, flush=True)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"Central deployment `{deployment}` for {name}", file=summary)
    state = wait(deployment, name, {"VALIDATED", "PUBLISHED", "PUBLISHING"})
    github_release(version, os.environ["GITHUB_SHA"])
    if state == "VALIDATED":
        central("/deployment/" + deployment)
    wait(deployment, name, {"PUBLISHED"})


if __name__ == "__main__":
    promote()
