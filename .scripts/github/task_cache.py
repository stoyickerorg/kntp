"""Export task outputs only, or seed a checkout-local cache from trusted main."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REPO = "stoyickerorg/kntp"
WORKFLOW = "warm-cache.yml"
LIMIT = 64 * 1024 * 1024
CACHE = Path(".gradle/main-cache")
KEY = re.compile("[0-9a-f]{32}")


def export(source, output):
    output.mkdir()
    size = 0
    for entry in sorted(source.iterdir(), key=lambda p: p.stat().st_size):
        if KEY.fullmatch(entry.name) and entry.is_file() and not entry.is_symlink():
            size += entry.stat().st_size
            if size > LIMIT:
                break
            os.link(entry, output / entry.name)


def install(data, digest, destination):
    if len(data) > LIMIT + 1024**2 or "sha256:" + hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Unexpected cache size or digest")
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        if sum(item.file_size for item in entries) > LIMIT or any(
            not KEY.fullmatch(item.filename) for item in entries
        ):
            raise ValueError("Invalid cache entries")
        destination.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination) as tmp:
            for item in entries:
                target = destination / item.filename
                if not target.exists():
                    path = Path(tmp) / item.filename
                    path.write_bytes(archive.read(item))
                    path.replace(target)
        print(f"Checked {len(entries)} entries in {len(data)} bytes")


def fetch():
    def api(path):
        return subprocess.check_output(["gh", "api", "--hostname", "github.com",
                                        f"repos/{REPO}/actions/{path}"], timeout=60)

    runs = json.loads(api(f"workflows/{WORKFLOW}/runs?branch=main&event=push&status=success&per_page=1"))
    for run in runs["workflow_runs"]:
        if (run["head_repository"]["full_name"] != REPO or run["head_branch"] != "main"
                or run["event"] != "push" or run["conclusion"] != "success"
                or run["path"] != f".github/workflows/{WORKFLOW}"):
            raise ValueError("Unexpected cache producer")
        for item in json.loads(api(f"runs/{run['id']}/artifacts"))["artifacts"]:
            if item["name"] == "gradle-tasks" and not item["expired"] and item["size_in_bytes"] <= LIMIT + 1024**2:
                marker = CACHE / "seed"
                if marker.exists() and marker.read_text() == item["digest"]:
                    return run["head_sha"]
                install(api(f"artifacts/{item['id']}/zip"), item["digest"], CACHE)
                marker.write_text(item["digest"])
                print("Seeded from", run["head_sha"])
                return run["head_sha"]
    print("No recent snapshot available")


def seed(job, exact):
    # A fallback from an earlier push already contains the imported main entries.
    if any(KEY.fullmatch(p.name) for p in CACHE.glob("*")):
        return "PR exact hit" if exact else "PR fallback hit"
    if job not in {"jvm", "android"}:
        return "Cold (no matching PR cache)"
    try:
        source = fetch()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f"::warning::Main snapshot unavailable ({type(error).__name__}). Building locally.")
        return "Cold (snapshot unavailable)"
    return f"Verified main snapshot `{source[:12]}`" if source else "Cold (no recent snapshot)"


def report():
    source = seed(os.environ["GITHUB_JOB"], os.getenv("EXACT") == "true")
    elapsed = max(0, int(time.time()) - int(os.environ["START"]))
    sizes = [p.stat().st_size for p in CACHE.glob("*") if KEY.fullmatch(p.name)]
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print("### Gradle task cache restore", file=summary)
        print(f"{source} · {len(sizes)} entries · {sum(sizes) / 2**20:.1f} MiB on disk · {elapsed}s",
              file=summary)


if __name__ == "__main__":
    if sys.argv[1:] == ["ci"]:
        report()
    elif sys.argv[1:] == ["fetch"]:
        fetch()
    elif len(sys.argv) == 4 and sys.argv[1] == "export":
        export(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        sys.exit("Expected ci, fetch or export SOURCE OUTPUT")
