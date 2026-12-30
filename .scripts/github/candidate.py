"""Bind a reviewed Swift manifest and Maven bundle to a single candidate run."""
import hashlib
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

OUT = Path("build/release")
BINARY = "KNTPCore.xcframework.zip"
MAVEN = "maven.zip"
RECORD = Path("release.json")
GROUP = "io.github.stoyickerorg.kntp"
REPO = "stoyickerorg/kntp"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(version):
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version), "Expected X.Y.Z")
    require((Path("changelog") / version).read_text().strip(), "Missing release notes")


LOCAL = 'path: "KNTPCore.xcframework"'


def local_manifest(source=None):
    if source:
        def read(path):
            return subprocess.check_output(["git", "show", f"{source}:{path}"], text=True)

        text = read("Package.swift")
        has_record = subprocess.check_output(["git", "ls-tree", source, "--", RECORD])
        info = json.loads(read(RECORD)) if has_record else None
    else:
        text = Path("Package.swift").read_text()
        info = json.loads(RECORD.read_text()) if RECORD.exists() else None
    if info:
        text = text.replace(remote(info["version"], info["files"][BINARY]), LOCAL)
    require(text.count(LOCAL) == 1, "Release record and Swift manifest disagree")
    return text


def remote(version, digest):
    url = f"https://github.com/{REPO}/releases/download/{version}/{BINARY}"
    return f'url: "{url}", checksum: "{digest}"'


def manifest(version, digest, source):
    local = local_manifest(source)
    return local.replace(LOCAL, remote(version, digest))


def bundle(version):
    repo = Path("kntp/build/candidate")
    root = repo / GROUP.replace(".", "/")
    targets = Path("gradle/native-targets.txt").read_text().split()
    variants = {"kntp-jvm", "kntp-android"} | {"kntp-" + t.replace("_", "") for t in targets}
    require({d.name for d in root.iterdir()} == variants | {"kntp"}, "Unexpected publication set")
    with zipfile.ZipFile(OUT / MAVEN, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(variants | {"kntp"}):
            folder = root / name / version
            prefix = f"{name}-{version}"
            pom = ET.parse(folder / (prefix + ".pom"))
            for key, value in (("groupId", GROUP), ("artifactId", name), ("version", version)):
                require(pom.findtext("{*}" + key) == value, f"Bad {key} for {name}")
            module = json.loads((folder / (prefix + ".module")).read_text())
            if name == "kntp":
                links = {v["available-at"]["module"] for v in module["variants"] if "available-at" in v}
                require(links == variants, "Root metadata does not resolve every variant")
            extension = {"kntp": ".jar", "kntp-jvm": ".jar", "kntp-android": ".aar"}.get(name, ".klib")
            for suffix in [extension, "-sources.jar", "-javadoc.jar"]:
                require((folder / (prefix + suffix)).stat().st_size, f"Empty {name}{suffix}")
            for item in sorted(folder.iterdir()):
                if item.suffix in {".pom", ".module", ".jar", ".aar", ".klib", ".json"}:
                    archive.write(item, item.relative_to(repo))


def record(version, source, run):
    validate(version)
    files = {f: sha(OUT / f) for f in (BINARY, MAVEN)}
    require(files[BINARY] == (OUT / "swift.sha256").read_text().strip(), "Swift checksum mismatch")
    return dict(version=version, source=source, run=run, files=files)


def verify(metadata, reviewed):
    expected = record(metadata["version"], os.environ["SOURCE"], os.environ["RUN"])
    require(metadata == expected, "Candidate identity or bytes differ")
    text = manifest(metadata["version"], metadata["files"][BINARY], expected["source"])
    path = Path("Package.swift")
    if reviewed:
        require(path.read_text() == text and json.loads(RECORD.read_text()) == expected,
                "The approved release metadata differs")
        subprocess.run(["git", "merge-base", "--is-ancestor", expected["source"], "HEAD"], check=True)
        subprocess.run(["git", "diff", "--exit-code", "--no-ext-diff", expected["source"], "HEAD",
                        "--", ".", ":(exclude)Package.swift", ":(exclude)release.json"], check=True)
    else:
        path.write_text(text)
        RECORD.write_text(json.dumps(expected, indent=2) + "\n")


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "local":
        print(local_manifest(), end="")
    elif command == "validate":
        validate(os.environ["VERSION"])
    elif command == "prepare":
        version = os.environ["VERSION"]
        validate(version)
        bundle(version)
        info = record(version, os.environ["GITHUB_SHA"], os.environ["GITHUB_RUN_ID"])
        (OUT / RECORD).write_text(json.dumps(info, indent=2) + "\n")
    else:
        require(command in {"pin", "verify"}, "Unknown command")
        metadata = json.loads((OUT / RECORD).read_text())
        verify(metadata, command == "verify")
