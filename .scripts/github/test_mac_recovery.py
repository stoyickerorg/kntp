import unittest
from unittest.mock import Mock

from mac_recovery import ACQUISITION, APPLE, BUILD, CAPACITY, REPO, queue_retry, recover


class RecoveryTest(unittest.TestCase):
    def setUp(self):
        repo = {"full_name": REPO}
        self.pr = dict(state="open", draft=False, base={"ref": "main"},
                       head=dict(sha="abc", repo=repo, ref="feature"))
        self.run = dict(id=10, path=BUILD, run_attempt=1, status="completed",
                        conclusion="failure", head_repository=repo, event="pull_request",
                        head_branch="feature", head_sha="abc",
                        pull_requests=[dict(number=2, base={"ref": "main"})])
        self.mac = dict(name="build", id=5, run_id=10, run_attempt=1, status="completed",
                        conclusion="cancelled", labels=["macos-15"], runner_id=0,
                        runner_name="", steps=[])
        self.gate = dict(self.mac, name="barrier-build", id=6, conclusion="failure")
        self.notes = [dict(path=".github", annotation_level="failure", message=ACQUISITION)]
        self.data = {
            "actions/runs/10": self.run,
            "pulls/2": self.pr,
            "actions/runs/10/attempts/1/jobs?per_page=100": dict(total_count=2, jobs=[self.mac, self.gate]),
            "check-runs/5/annotations?per_page=100": self.notes,
            "git/ref/heads/main": {"object": {"sha": "abc"}},
        }

    def requests(self, attempt=1):
        api = Mock(side_effect=lambda path, method="GET": self.data[path] if method == "GET" else None)
        recover(10, attempt, api)
        return [c.args for c in api.call_args_list if len(c.args) > 1]

    def test_build_with_repeated_capacity_notices(self):
        self.notes.extend([dict(path=".github", annotation_level="notice", message=CAPACITY)] * 3)
        for name in ["build", "Apple tests"]:
            self.mac["name"] = name
            self.assertEqual(self.requests(), [("actions/jobs/5/rerun", "POST")])

    def test_swift_push(self):
        self.run.update(path=APPLE, event="push", head_branch="main", conclusion="cancelled")
        self.mac.update(name="swift", labels=["macos-latest"])
        self.gate["conclusion"] = "success"
        self.assertEqual(self.requests(), [("actions/jobs/5/rerun", "POST")])
        self.run["head_sha"] = "old"
        self.assertFalse(self.requests())

    def test_pr_recovery_ignores_only_skipped_queue_jobs(self):
        jobs = self.data["actions/runs/10/attempts/1/jobs?per_page=100"]
        jobs["jobs"].append(dict(self.gate, name="swift", id=7))
        jobs["jobs"].extend(dict(self.mac, name=f"{prefix}-{i}", conclusion="skipped")
                            for prefix in ("retry", "inspect") for i in range(1, 4))
        jobs["total_count"] = len(jobs["jobs"])
        self.assertEqual(self.requests(), [("actions/jobs/5/rerun", "POST")])
        jobs["jobs"][-1]["name"] = "tests"
        self.assertFalse(self.requests())

    def queue(self):
        branch = "gh-readonly-queue/main/pr-4-abc"
        self.run.update(event="merge_group", head_branch=branch, pull_requests=[],
                        status="in_progress", conclusion=None)
        self.data["git/ref/heads/" + branch] = {"object": {"sha": "abc"}}
        self.gate.update(status="queued", conclusion=None)
        return branch

    def retry(self, name="build"):
        # A second argument would be a write. The queue path needs reads only.
        return queue_retry(10, 1, "abc", name, lambda path: self.data[path])

    def test_queue_retries_only_the_immediate_unassigned_job(self):
        self.queue()
        for name in ("build", "retry-1", "retry-2"):
            self.mac["name"] = name
            self.assertTrue(self.retry(name))
        self.assertFalse(self.retry("build"))
        self.mac["name"] = "retry-3"
        self.assertFalse(self.retry("retry-3"))
        self.run.update(status="completed", conclusion="failure")
        self.mac["name"] = "build"
        self.gate.update(status="completed", conclusion="failure")
        self.assertFalse(self.requests())

    def test_queue_fails_closed(self):
        branch = self.queue()
        for obj, field, value in [
            (self.mac, "runner_id", 1), (self.mac, "runner_name", "mac"),
            (self.mac, "steps", [{}]), (self.mac, "conclusion", "failure"),
            (self.mac, "conclusion", "timed_out"), (self.mac, "run_attempt", 2),
            (self.mac, "labels", ["ubuntu-latest"]), (self.mac, "run_id", 11),
            (self.run, "event", "pull_request"), (self.run, "head_sha", "old"),
            (self.run, "run_attempt", 2), (self.run, "status", "completed"),
            (self.run, "head_branch", "gh-readonly-queue/other/pr-4-abc"),
            (self.data["git/ref/heads/" + branch]["object"], "sha", "new"),
            (self.data["actions/runs/10/attempts/1/jobs?per_page=100"], "total_count", 3),
        ]:
            with self.subTest(field=field, value=value):
                old, obj[field] = obj[field], value
                self.assertFalse(self.retry())
                obj[field] = old
        failure = self.notes[0]
        notice = dict(failure, annotation_level="notice", message=CAPACITY)
        manual = dict(failure, message="Cancelled by user")
        for notes in ([], [manual], [notice], [failure, manual], [failure] * 100):
            self.notes[:] = notes
            self.assertFalse(self.retry())
        self.notes[:] = [failure, notice, notice]
        self.assertTrue(self.retry())

    def test_no_retry(self):
        for obj, field, value in [
            (self.run, "run_attempt", 2), (self.run, "path", "unknown"),
            (self.run, "head_repository", {"full_name": "other/repo"}),
            (self.pr, "draft", True), (self.pr, "state", "closed"),
            (self.pr, "base", {"ref": "other"}), (self.pr["head"], "sha", "new"),
            (self.mac, "steps", [{}]), (self.mac, "runner_id", 9),
            (self.mac, "runner_name", "assigned"), (self.mac, "conclusion", "failure"),
            (self.mac, "labels", ["ubuntu-latest"]), (self.gate, "name", "JVM and Android checks"),
            (self.notes[0], "message", "Manually cancelled"),
        ]:
            with self.subTest(field=field):
                old, obj[field] = obj[field], value
                self.assertFalse(self.requests())
                obj[field] = old

    def test_manual_rerun_after_previous_attempts(self):
        for attempt in (2, 5):
            self.run.update(run_attempt=attempt, triggering_actor={"type": "User"})
            self.mac.update(run_attempt=attempt)
            self.gate.update(run_attempt=attempt)
            self.data[f"actions/runs/10/attempts/{attempt}/jobs?per_page=100"] = dict(
                total_count=2, jobs=[self.mac, self.gate])
            self.assertEqual(self.requests(attempt), [("actions/jobs/5/rerun", "POST")])
            self.assertFalse(self.requests(attempt - 1))
            self.mac.update(run_attempt=attempt - 1)
            self.assertFalse(self.requests(attempt))

    def test_automatic_or_unknown_rerun(self):
        self.run.update(run_attempt=2, actor={"type": "User"})
        for actor in ({"type": "Bot"}, None, {}):
            self.run.update(triggering_actor=actor)
            self.assertFalse(self.requests(2))

    def test_duplicate_delivery(self):
        reads = iter([self.run, dict(self.run, run_attempt=2)])
        api = Mock(side_effect=lambda path: next(reads) if path == "actions/runs/10" else self.data[path])
        self.assertIn("already retried", recover(10, 1, api))


if __name__ == "__main__":
    unittest.main()
