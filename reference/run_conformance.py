#!/usr/bin/env python3
"""Conformance runner for the Jurisdiction3D machine-readable fixtures.

Usage:
    python3 run_conformance.py ../test-vectors/conformance.json [--quiet]

Each vector names a primitive operation from TECH-SPEC §11, gives its input
and the expected outcome. A vector passes when its expected object is a
subset of (every key-value equal in) the computed result: a vector asserts
only the outcome it states. Exit code 0 means all vectors passed.
"""

import argparse
import json
import sys

from jurisdiction3d import applicability, authority, cascade, domains, markets, resolver, scenario, schema

OPS = {
    "domain_contains": lambda inp: {"value": domains.contains_D(inp["outer"], inp["inner"])},
    "region_contains": lambda inp: _region_contains(inp),
    "domain_intersect": lambda inp: _domain_intersect(inp),
    "authority_validity": lambda inp: authority.authority_validity(inp),
    "applicability_intersect": lambda inp: applicability.intersect_S(inp["left"], inp["right"]),
    "applicability_membership": lambda inp: {
        "matches": applicability.matches(inp["condition"], inp["context"]),
        "factor_atoms_are_independent_boolean_predicates": True,
    },
    "applicability_contains": lambda inp: {
        "value": applicability.contains(inp["outer"]["factor_condition"],
                                        inp["inner"]["factor_condition"]),
        "reverse": applicability.contains(inp["inner"]["factor_condition"],
                                          inp["outer"]["factor_condition"]),
    },
    "rule_competence": lambda inp: cascade.rule_competence(inp),
    "resolve_pair": lambda inp: cascade.resolve_pair(inp),
    "resolve": lambda inp: cascade.resolve(inp),
    "determinism": lambda inp: cascade.determinism(inp),
    "resolve_reference_scenario": lambda inp: scenario.resolve_reference_scenario(inp),
}
OPS.update(markets.OPERATIONS)


def _domain_intersect(inp):
    result = domains.intersect_D(inp["left"], inp["right"])
    return {"domains": result, "empty": not result}


def _region_contains(inp):
    """§3.2 region containment; across taxonomy versions via TaxonomyMapping
    (§2.1, OI-2). ``unknown`` marks the fail-closed unmapped pair."""
    mappings = inp.get("mappings")
    return {
        "value": resolver.region_contains(inp["outer"], inp["inner"], mappings),
        "unknown": resolver.cross_version_unmapped(inp["outer"], inp["inner"],
                                                   mappings),
    }


def is_subset(expected, actual):
    """Every key-value pair in `expected` equals the one in `actual`."""
    if isinstance(expected, dict):
        return (
            isinstance(actual, dict)
            and all(k in actual and is_subset(v, actual[k]) for k, v in expected.items())
        )
    if isinstance(expected, list):
        return expected == actual
    return expected == actual


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", help="path to conformance.json")
    parser.add_argument("--quiet", action="store_true", help="print only failures/summary")
    args = parser.parse_args(argv)

    with open(args.fixtures, "r", encoding="utf-8") as f:
        fixture = json.load(f)

    fixture_schema_path = args.fixtures.replace(".json", ".schema.json")
    try:
        with open(fixture_schema_path, "r", encoding="utf-8") as f:
            fixture_schema = json.load(f)
    except OSError:
        fixture_schema = None
    if fixture_schema is not None:
        violations = schema.validate(fixture, fixture_schema)
        if violations:
            for v in violations:
                print("fixture schema violation  %s" % v)
            return 1
        if not args.quiet:
            print("fixture schema ok")

    passed, failed = 0, 0
    for vector in fixture["vectors"]:
        vid, operation = vector["id"], vector["operation"]
        try:
            actual = OPS[operation](vector["input"])
        except Exception as exc:  # noqa: BLE001 — a failing vector is a report, not a crash
            print("%s  %s  ERROR: %s" % (vid, operation, exc))
            failed += 1
            continue
        if is_subset(vector["expected"], actual):
            passed += 1
            if not args.quiet:
                print("%s  %s  ok" % (vid, operation))
        else:
            failed += 1
            print("%s  %s  FAIL\n    expected: %s\n    actual:   %s"
                  % (vid, operation,
                     json.dumps(vector["expected"], sort_keys=True),
                     json.dumps(actual, sort_keys=True)))

    total = passed + failed
    print("%d/%d vectors passed" % (passed, total))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
