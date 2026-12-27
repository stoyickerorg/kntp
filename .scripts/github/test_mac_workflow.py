import itertools
import subprocess
import re
import unittest
from pathlib import Path


WORKFLOW = (Path(__file__).resolve().parents[2] / ".github/workflows/build.yml").read_text()


class MacWorkflowTest(unittest.TestCase):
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

    def check_barrier(self, results, expected, portable="success"):
        with self.subTest(results=results):
            run = subprocess.run(["bash", "-e", "-c", self.script],
                                 env={"PORTABLE": portable, "RESULTS": " ".join(results)}, capture_output=True)
            self.assertEqual(run.returncode, 0 if expected else 1, run.stderr)
