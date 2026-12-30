import unittest

from platforms import ALL, require, select


class PlatformTests(unittest.TestCase):
    def test_scopes(self):
        for path in ["unknown", ".github/workflows/verify.yml", "kntp/src/commonMain/Test.kt",
                     "samples/swiftui/build.gradle.kts"]:
            self.assertEqual(select([path]), ALL)
        self.assertEqual(select([]), ALL)
        self.assertEqual(select(["CONTRIBUTING.md"]), set())
        self.assertEqual(select(["README.md", "kntp/src/linuxTest/A.kt"]), {"apple", "linux"})
        self.assertEqual(select(["kntp/src/jvmAndAndroidMain/A.kt"]), {"jvm", "android"})

    def test_queue_requires_exact_plan(self):
        jobs = {k: {"result": "success"} for k in ALL | {"plan", "metadata", "cross", "arm"}}
        jobs["plan"]["outputs"] = {k: "true" for k in ALL}
        require(jobs)
        for result in ["failure", "cancelled", "skipped"]:
            jobs["apple"]["result"] = result
            with self.assertRaises(SystemExit):
                require(jobs)
        jobs["plan"]["outputs"]["apple"] = "false"
        require(jobs)
        del jobs["arm"]
        with self.assertRaises(SystemExit):
            require(jobs)
