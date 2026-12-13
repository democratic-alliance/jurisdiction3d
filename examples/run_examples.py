"""Run the worked examples through the record-level resolver (§6.5).

Each example is a self-contained JSON file with the records a snapshot is
built from (policy, authorities, rules, relationships, optional
taxonomy_mappings and d0_grants), one action, and the expected outcome. The
runner builds the snapshot (content-addressed, §6.1), resolves the action and
checks the expectation: `result`, optionally `applicable`, `reason`, and
`flags` (reasons that must appear in the Sigma trace).

Usage: python3 run_examples.py [file.json ...]   (default: all *.json here)
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "reference"))

from jurisdiction3d import resolver  # noqa: E402


def run_example(path):
    with open(path, "r", encoding="utf-8") as f:
        ex = json.load(f)

    snap = {
        "snapshot_id": "snap:%s" % ex["example"],
        "as_of": ex["as_of"],
        "rules": ex["rules"],
        "authorities": ex["authorities"],
        "relationships": ex.get("relationships") or [],
    }
    for key in ("taxonomy_mappings", "d0_grants"):
        if ex.get(key):
            snap[key] = ex[key]
    snap = resolver.freeze_snapshot(snap)

    decision, trace = resolver.resolve(ex["action"], ex["as_of"], snap,
                                       ex["policy"])

    expected = ex["expected"]
    checks = [("result", decision.get("result") == expected.get("result"))]
    if "applicable" in expected:
        checks.append(("applicable",
                       decision.get("applicable") == expected["applicable"]))
    if "reason" in expected:
        checks.append(("reason", decision.get("reason") == expected["reason"]))
    if expected.get("flags"):
        reasons = {e.get("reason") for e in trace}
        checks.append(("flags", all(f in reasons for f in expected["flags"])))
    ok = all(v for _, v in checks)
    return ok, decision, trace, checks


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*",
                        help="example files (default: every *.json here)")
    parser.add_argument("--quiet", action="store_true",
                        help="print only the per-example line")
    args = parser.parse_args(argv)

    files = args.files or sorted(
        os.path.join(here, f) for f in os.listdir(here) if f.endswith(".json")
    )
    failed = 0
    for path in files:
        ok, decision, _trace, checks = run_example(path)
        name = os.path.basename(path)
        line = "%-38s %s  result=%s" % (
            name, "PASS" if ok else "FAIL", decision.get("result"))
        if decision.get("applicable") is not None:
            line += " applicable=%s" % decision["applicable"]
        if decision.get("reason"):
            line += " reason=%s" % decision["reason"]
        print(line)
        if not ok:
            failed += 1
            if not args.quiet:
                for what, passed in checks:
                    if not passed:
                        print("    failed check: %s" % what)
    print("%d/%d examples passed" % (len(files) - failed, len(files)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
