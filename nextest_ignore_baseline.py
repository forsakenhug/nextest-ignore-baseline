"""Compare ignored Rust tests in a nextest JSON inventory to a reviewed baseline."""
import argparse
import json
import sys
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def inventory(data):
    count, suites = data["test-count"], data["rust-suites"]
    if type(count) is not int or count < 1 or not isinstance(suites, dict):
        raise ValueError("expected a nonempty full nextest test inventory")
    actual_count, ignored = 0, set()
    for binary, suite in suites.items():
        if suite["binary-id"] != binary or suite.get("status", "listed") != "listed":
            raise ValueError(f"binary ID mismatch or suite not listed: {binary!r}")
        cases = suite["testcases"]
        if not isinstance(cases, dict):
            raise ValueError(f"invalid testcases for {binary!r}")
        actual_count += len(cases)
        for test, record in cases.items():
            flag = record["ignored"]
            if type(flag) is not bool:
                raise ValueError(f"invalid ignored flag: {binary!r}, {test!r}")
            if flag:
                ignored.add((binary, test))
    if actual_count != count:
        raise ValueError(f"test-count is {count}; found {actual_count} test cases")
    return ignored


def reviewed(data):
    result = set()
    for binary, tests in data.items():
        for test, reason in tests.items():
            if not isinstance(reason, str) or not reason.strip():
                raise ValueError(f"baseline needs a reason: {binary!r}, {test!r}")
            result.add((binary, test))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--baseline", type=Path, help="reviewed binary ID -> test name -> reason")
    args = parser.parse_args()
    try:
        current = inventory(read(args.inventory))
        expected = reviewed(read(args.baseline)) if args.baseline else set()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    for label, tests in (("NEW IGNORE", current - expected),
                         ("STALE BASELINE", expected - current)):
        for binary, test in sorted(tests):
            print(f"{label}: {binary} / {test}")
    print(f"{len(current)} ignored; {len(current & expected)} reviewed")
    return int(current != expected)


if __name__ == "__main__":
    sys.exit(main())
