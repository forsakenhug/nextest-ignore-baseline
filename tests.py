import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

CLI = Path(__file__).with_name("nextest_ignore_baseline.py")


def listing(*entries):
    suites = {}
    for binary, name, ignored in entries:
        suites.setdefault(binary, {"binary-id": binary, "status": "listed",
                                   "testcases": {}})["testcases"][name] = {"ignored": ignored}
    return {"test-count": len(entries), "rust-suites": suites}


class BaselineTests(unittest.TestCase):
    def run_cli(self, data, baseline=None):
        with TemporaryDirectory(dir=CLI.parent) as tmp:
            root = Path(tmp)
            (root / "tests.json").write_text(data if isinstance(data, str) else json.dumps(data),
                                             encoding="utf-8-sig")
            command = [sys.executable, str(CLI), "tests.json"]
            if baseline is not None:
                (root / "baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
                command += ["--baseline", "baseline.json"]
            return subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)

    def test_clean(self):
        self.assertEqual(self.run_cli(listing(("pkg", "refs::runs", False))).returncode, 0)

    def test_four_ignored_despite_normal_test(self):
        names = ["sort", "append", "empty", "wrap"]
        result = self.run_cli(listing(("codec", "runs", False),
                                      *(("codec", f"refs::{n}", True) for n in names)))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.count("NEW IGNORE: codec / refs::"), 4)

    def test_reviewed_is_accepted(self):
        self.assertEqual(self.run_cli(listing(("pkg", "test", True)),
                                     {"pkg": {"test": "Linux fixture tracked in #42"}}).returncode, 0)

    def test_same_test_name_in_distinct_binaries(self):
        result = self.run_cli(listing(("a", "test", True), ("b", "test", True)),
                              {"a": {"test": "#42"}})
        self.assertEqual(result.returncode, 1)
        self.assertIn("NEW IGNORE: b / test", result.stdout)

    def test_reenabled_test_requires_removing_baseline(self):
        result = self.run_cli(listing(("pkg", "test", False)), {"pkg": {"test": "#42"}})
        self.assertEqual(result.returncode, 1)
        self.assertIn("STALE BASELINE: pkg / test", result.stdout)

    def test_skipped_suite_is_not_clean(self):
        data = listing(("pkg", "test", False))
        data["rust-suites"]["pkg"]["status"] = "skipped"
        self.assertEqual(self.run_cli(data).returncode, 2)

    def test_count_and_type_validated(self):
        data = listing(("pkg", "test", False))
        data["test-count"] += 1
        for invalid in (data, listing(("pkg", "test", "false")), listing()):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.run_cli(invalid).returncode, 2)

    def test_blank_reason_or_duplicate_key_invalid(self):
        data = listing(("pkg", "test", True))
        self.assertEqual(self.run_cli(data, {"pkg": {"test": " "}}).returncode, 2)
        self.assertEqual(self.run_cli('{"test-count":1,"test-count":2}').returncode, 2)


if __name__ == "__main__":
    unittest.main()
