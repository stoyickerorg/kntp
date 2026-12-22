import itertools
import re
import subprocess
import unittest
from pathlib import Path


WORKFLOW = (Path(__file__).resolve().parents[2] / ".github/workflows/build.yml").read_text()


class MacWorkflowTest(unittest.TestCase):
    def test_swift_requires_a_successful_probe_on_pr_and_queue(self):
        gate = WORKFLOW.split("  swift:\n", 1)[1].split("  barrier-build:", 1)[0]
        for event in ("pull_request", "merge_group"):
            self.assertIn(f"github.event_name == '{event}'", gate)
        for job in ("build", "retry-1", "retry-2", "retry-3"):
            self.assertIn(f"needs.{job}.outputs.swift", gate)
        command = gate.split("        run: ", 1)[1].strip()
        for result in ("success", "failure", "skipped", "cancelled", ""):
            with self.subTest(result=result):
                run = subprocess.run(["bash", "-ec", command], env={"PROBE": result})
                self.assertEqual(run.returncode == 0, result == "success")

    def test_inspect_both_runner_outcomes_at_each_stage(self):
        for index, job in enumerate(("build", "retry-1", "retry-2"), 1):
            result = f"needs.{job}.result"
            self.assertIn(
                f"  inspect-{index}:\n    needs: {job}\n"
                "    if: always() && github.event_name == 'merge_group' && "
                f"({result} == 'cancelled' || {result} == 'abandoned')",
                WORKFLOW,
            )

    def test_barrier_requires_one_success_after_only_unassigned_attempts(self):
        barrier = WORKFLOW.split("  barrier-build:\n", 1)[1]
        self.script = re.search(r"        run: \|\n((?:          .*\n)+)", barrier).group(1)
        for count in range(4):
            for prefix in itertools.product(("cancelled", "abandoned"), repeat=count):
                results = [*prefix, "success"] + ["skipped"] * (3 - count)
                self.check_barrier(results, True)
        for results in (
            "abandoned skipped skipped skipped",
            "abandoned cancelled abandoned cancelled",
            "failure success skipped skipped",
            "abandoned failure skipped skipped",
            "skipped skipped skipped skipped",
        ):
            self.check_barrier(results.split(), False)

        self.check_barrier(["success", "skipped", "skipped", "skipped"], False, "failure")

        for job in ("LINUX_X64", "LINUX_ARM64"):
            self.check_barrier(["success", "skipped", "skipped", "skipped"], False, **{job: "failure"})

    def check_barrier(self, results, expected, portable="success", **overrides):
        with self.subTest(results=results):
            run = subprocess.run(["bash", "-e", "-c", self.script],
                                 env={"PORTABLE": portable, "RESULTS": " ".join(results),
                                      "LINUX_X64": "success", "LINUX_ARM64": "success", **overrides},
                                 capture_output=True)
            self.assertEqual(run.returncode, 0 if expected else 1, run.stderr)
