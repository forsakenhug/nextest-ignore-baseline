# Nextest Ignore Baseline

Keep a green Rust test run from silently gaining more ignored tests. Compare the **compiled test inventory** with a reviewed list of exceptions, keyed by test binary and full test name. The check reports new ignores and obsolete exceptions; it never runs or re-enables a test.

```sh
cargo nextest list -p my-crate --ignore-default-filter --message-format json > inventory.json
python nextest_ignore_baseline.py inventory.json
python nextest_ignore_baseline.py inventory.json --baseline ignores.json
python -m unittest -v tests
```

Run the comparison only after inventory generation succeeds. Use an unfiltered full inventory for the intended package, features and platform; keep a separate baseline per matrix configuration if they differ. The tool checks inventory shape and listed suites, not that the caller selected the required package or features. Doctests are outside the nextest inventory. Python 3.9+; no Python dependencies.

Optional `ignores.json` (omit it to disallow all ignores):

```json
{
  "my-crate": {
    "tests::requires_device": "Tracked in #42; fixture unavailable in ordinary CI"
  }
}
```

Exit codes: **0** matches baseline, **1** new ignore or obsolete baseline entry, **2** invalid or incomplete inventory/baseline. A reason must be present in the baseline; the checker does not retrieve Rust source attribute text or validate the referenced issue. Retain your normal test job: this is a separate check on what it skips.

The unit tests exercise the real Python CLI against synthetic inventories based on the [nextest test-list schema](https://github.com/nextest-rs/nextest/blob/main/nextest-runner/jsonschemas/test-list.json). The codec case is a reproduction of the inventory condition, not a run of the codec or proof of its correctness.
