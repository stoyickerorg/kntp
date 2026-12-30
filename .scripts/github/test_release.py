import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import candidate
import promote


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        template = Path(".scripts/github/Package.local.swift")
        content = template.read_text()
        os.chdir(tmp.name)
        template.parent.mkdir(parents=True)
        template.write_text(content)
        Path("changelog").mkdir()
        Path("changelog/1.2.3").write_text("Notes")
        candidate.OUT.mkdir(parents=True)
        for file in (candidate.BINARY, candidate.MAVEN):
            (candidate.OUT / file).write_bytes(b"fixture")
        (candidate.OUT / "swift.sha256").write_text(candidate.sha(candidate.OUT / candidate.BINARY))
        self.git("init", "-q")
        self.git("add", "changelog", ".scripts")
        self.git("commit", "-qm", "source")
        source = self.git("rev-parse", "HEAD")
        self.info = candidate.record("1.2.3", source, "123")
        env = patch.dict(os.environ, SOURCE=source, RUN="123", GITHUB_SHA=source,
                         GITHUB_STEP_SUMMARY="summary", DEPLOYMENT="a" * 32)
        env.start()
        self.addCleanup(env.stop)
        candidate.verify(self.info, False)
        self.git("add", "Package.swift", "release.json")
        self.git("commit", "-qm", "pin")

    @staticmethod
    def git(*args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                                        "-c", "commit.gpgsign=false", *args], text=True).strip()

    def test_exact_release_tree(self):
        candidate.verify(self.info, True)
        Path("other").touch()
        self.git("add", "other")
        self.git("commit", "-qm", "unexpected")
        with self.assertRaises(subprocess.CalledProcessError):
            candidate.verify(self.info, True)

    def test_tampering(self):
        for file in (candidate.OUT / candidate.BINARY, candidate.OUT / candidate.MAVEN,
                     Path("Package.swift"), candidate.OUT / "swift.sha256"):
            original = file.read_bytes()
            file.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                candidate.verify(self.info, True)
            file.write_bytes(original)

    @patch("promote.github_release")
    @patch("promote.central")
    def test_resume_does_not_upload_again(self, central, github):
        name = "kntp-1.2.3-" + candidate.sha(candidate.RECORD)
        status = lambda state: json.dumps(dict(deploymentState=state, deploymentName=name))
        central.side_effect = [status("VALIDATED"), "", status("PUBLISHED")]
        promote.promote()
        self.assertIn("/deployment/", central.call_args_list[1].args[0])
        github.assert_called_once()
        central.reset_mock()
        central.side_effect = [status("PUBLISHED")] * 2
        promote.promote()
        self.assertTrue(all(c.args[0].startswith("/status") for c in central.call_args_list))

    @patch("promote.github_release")
    @patch("promote.central")
    def test_unrelated_deployment(self, central, github):
        central.return_value = '{"deploymentName":"wrong","deploymentState":"VALIDATED"}'
        with self.assertRaises(ValueError):
            promote.promote()
        github.assert_not_called()

    @patch("promote.github_release", side_effect=RuntimeError("GitHub unavailable"))
    @patch("promote.central")
    def test_github_failure_does_not_promote(self, central, github):
        name = "kntp-1.2.3-" + candidate.sha(candidate.RECORD)
        central.return_value = json.dumps(dict(deploymentName=name, deploymentState="VALIDATED"))
        with self.assertRaises(RuntimeError):
            promote.promote()
        central.assert_called_once()
