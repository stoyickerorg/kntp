"""Plan changes conservatively and reject missing, cancelled or unexpected jobs."""
import json
import os
import subprocess
import sys

ALL = {"jvm", "android", "linux", "apple"}
SCOPES = {
    "jvm": ("kntp/src/jvmTest/", "samples/multiplatform-kotlin/jvm/src/"),
    "android": ("kntp/src/androidMain/", "samples/android/src/", "samples/multiplatform-kotlin/android/src/"),
    "apple": ("kntp/src/appleMain/", "kntp/src/appleTest/", "kntp/src/nativeInterop/",
              "Sources/", "Tests/", "samples/swiftui/", "samples/multiplatform-kotlin/iOS"),
    "linux": ("kntp/src/linuxMain/", "kntp/src/linuxTest/"),
}


def select(paths):
    selected = set()
    for path in paths:
        if path in {"CONTRIBUTING.md", "MAINTENANCE.md", "COMPATIBILITY.md", ".github/MERGING.md"}:
            continue
        if path.endswith((".kts", ".gradle")):
            return ALL
        if path in ("README.md", "Package.swift"):
            selected.add("apple")
        elif path.startswith("kntp/src/jvmAndAndroidMain/"):
            selected.update(["jvm", "android"])
        else:
            for platform, prefixes in SCOPES.items():
                if path.startswith(prefixes):
                    selected.add(platform)
                    break
            else:
                return ALL
    return selected if paths else ALL


def plan():
    if not os.getenv("BASE") or not os.getenv("HEAD_SHA"):
        return ALL
    operator = "..." if os.environ["GITHUB_EVENT_NAME"] == "pull_request" else ".."
    try:
        diff = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z",
                                        os.environ["BASE"] + operator + os.environ["HEAD_SHA"], "--"])
        return select(diff.decode().split("\0")[:-1])
    except (subprocess.CalledProcessError, UnicodeError):
        return ALL


def require(jobs):
    outputs = jobs["plan"]["outputs"]
    expected = {"plan": "success", "metadata": "success"}
    for platform in ALL:
        expected[platform] = {"true": "success", "false": "skipped"}[outputs[platform]]
    expected["cross"] = expected["arm"] = expected["linux"]
    actual = {name: job["result"] for name, job in jobs.items()}
    if expected != actual:
        raise SystemExit(f"Expected {expected}, received {actual}")


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        selected = plan()
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            for target in sorted(ALL):
                print(f"{target}={str(target in selected).lower()}", file=out)
    else:
        require(json.loads(os.environ["JOBS"]))
