import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import merge_policy


class PolicyTest(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path(".github/merge-policy.json").read_text())
        self.repo = "repos/" + self.config["repository"]
        self.live = dict(self.config["settings"], owner={"type": "Organization"})
        self.rules = [json.loads(Path(f".github/rulesets/{name}.json").read_text())
                      for name in ("main", "reviews")]
        self.rules[1]["rules"].append({"type": "merge_queue", "parameters": self.config["queue"]})
        self.writes = []

    def api(self, path, method="GET", body=None):
        if method != "GET":
            self.writes.append((path, method, body))
            return body
        if path == self.repo:
            return self.live
        if "?" in path:
            return [dict(id=i, name=rule["name"]) for i, rule in enumerate(self.rules)]
        return self.rules[int(path.split("/")[-1])]

    def run_policy(self, *args):
        with patch.object(merge_policy, "api", self.api), patch.object(sys, "argv", ["policy", *args]):
            merge_policy.main()

    def test_check_detects_ci_bypass_without_writes(self):
        self.rules[0]["bypass_actors"] = [{"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "always"}]
        with self.assertRaisesRegex(SystemExit, "Require PR"):
            self.run_policy("--check")
        self.assertFalse(self.writes)

    def test_repair_only_changed_settings(self):
        self.live["allow_squash_merge"] = True
        self.run_policy()
        self.assertEqual(self.writes, [(self.repo, "PATCH", self.config["settings"])])

    def test_queue_requires_organization_before_any_write(self):
        self.rules[1]["rules"].pop()
        self.live["owner"]["type"] = "User"
        with self.assertRaisesRegex(SystemExit, "organization"):
            self.run_policy()
        self.assertFalse(self.writes)
        self.live["owner"]["type"] = "Organization"
        self.run_policy()
        self.assertEqual(len(self.writes), 1)
        policy = self.writes[0][2]
        self.assertEqual(policy["bypass_actors"], [])
        self.assertEqual({rule["type"] for rule in policy["rules"]}, {"pull_request", "merge_queue"})
        queue = next(rule for rule in policy["rules"] if rule["type"] == "merge_queue")
        self.assertEqual(queue["parameters"]["merge_method"], "REBASE")

    def test_remove_legacy_bypass_in_place(self):
        self.rules[1]["name"] = "Require an approval on main with PR-only admin bypass"
        self.rules[1]["bypass_actors"] = [{"actor_type": "User", "actor_id": 1732935, "bypass_mode": "pull_request"}]
        self.run_policy()
        self.assertEqual(len(self.writes), 1)
        path, method, policy = self.writes[0]
        self.assertEqual((path, method), (self.repo + "/rulesets/1", "PUT"))
        self.assertEqual(policy["bypass_actors"], [])

    def test_move_queue_without_exempting_ci(self):
        self.rules[0]["rules"][-1]["parameters"]["strict_required_status_checks_policy"] = True
        self.rules[0]["rules"].append(self.rules[1]["rules"].pop())
        self.run_policy()
        reviews, main = [body for _, _, body in self.writes]
        self.assertIn("merge_queue", {r["type"] for r in reviews["rules"]})
        self.assertEqual(main["bypass_actors"], [])
        checks = next(r["parameters"] for r in main["rules"] if r["type"] == "required_status_checks")
        self.assertFalse(checks["strict_required_status_checks_policy"])
        self.assertEqual({c["context"] for c in checks["required_status_checks"]},
                         {"Confirm required platform checks passed", "Scan Kotlin and Java with CodeQL",
                          "Check formatting and automation"})
        scanning = next(r["parameters"] for r in main["rules"] if r["type"] == "code_scanning")
        self.assertEqual(scanning["code_scanning_tools"], [
            {"tool": "CodeQL", "alerts_threshold": "errors", "security_alerts_threshold": "all"}])

    def test_dismiss_stale_reviews_without_last_push_approval(self):
        review = next(r["parameters"] for r in self.rules[1]["rules"] if r["type"] == "pull_request")
        self.assertTrue(review["dismiss_stale_reviews_on_push"])
        self.assertFalse(review["require_last_push_approval"])
