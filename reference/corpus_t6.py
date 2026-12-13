"""T-6 corpus test: S/Sc orthogonality (TECH-SPEC §2.3, §13.5 OI-1).

Loads the published corpus (`test-vectors/corpus-t6.json`) and verifies that
real norms vary `Sc` independently of `D` and `S`:

1. `ds_scale_pairs` — a pair of entries with identical `D` and identical `S`
   (subject classes and factor condition, compared in canonical DNF form) but
   different `Sc`. This proves `Sc` is not derivable from `(D, S)`.
2. `sc_domain_pairs` — a pair with identical `Sc` but different `D`. This
   proves `Sc` does not determine `D` either.
3. `sc_coverage` — every scale level 0-3 occurs in the corpus.

The corpus is orthogonal iff all three hold; OI-1 then closes with `Sc`
retained, and the `Region` shape freezes with both axes (§2.4).

Usage: python3 corpus_t6.py ../test-vectors/corpus-t6.json
"""

import argparse
import json
import re
import sys

from jurisdiction3d import applicability

D_PATTERN = re.compile(r"^D[0-2](\.[a-z0-9-]+)*$")
SCALES = {0, 1, 2, 3}


def canonical_condition(condition):
    """Canonical comparable form of a factor condition (DNF)."""
    dnf = applicability.to_dnf(condition)
    return tuple(sorted(tuple(sorted(conj)) for conj in dnf))


def canonical_S(S):
    classes = tuple(sorted(S.get("subject_classes") or []))
    return classes, canonical_condition(S.get("factor_condition"))


def validate_entry(entry):
    """Return a list of validation errors for one corpus entry."""
    errors = []
    for field in ("id", "instrument", "authority", "D", "S", "Sc"):
        if field not in entry:
            errors.append("%s: missing field %r" % (entry.get("id"), field))
    if errors:
        return errors
    if not entry["D"]:
        errors.append("%s: D must not be empty" % entry["id"])
    for d in entry["D"]:
        if not D_PATTERN.match(d):
            errors.append("%s: bad domain path %r" % (entry["id"], d))
    S = entry["S"]
    if not S.get("subject_classes"):
        errors.append("%s: S.subject_classes must not be empty" % entry["id"])
    try:
        canonical_condition(S.get("factor_condition"))
    except ValueError as exc:
        errors.append("%s: bad factor condition (%s)" % (entry["id"], exc))
    Sc = entry["Sc"]
    if not Sc or not set(Sc) <= SCALES:
        errors.append("%s: Sc must be a non-empty subset of {0,1,2,3}" % entry["id"])
    return errors


def check(entries):
    """Run the T-6 orthogonality test. Returns the verdict record."""
    errors = [e for entry in entries for e in validate_entry(entry)]

    by_ds = {}
    by_sc = {}
    for entry in entries:
        key = (tuple(sorted(entry["D"])), canonical_S(entry["S"]))
        by_ds.setdefault(key, []).append(entry)
        for sc in entry["Sc"]:
            by_sc.setdefault(sc, set()).add(entry["id"])

    # (a) same D, same S, different Sc: Sc is not derivable from (D, S).
    ds_scale_pairs = []
    for (D, S), group in sorted(by_ds.items()):
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if set(a["Sc"]) != set(b["Sc"]):
                    ds_scale_pairs.append({
                        "D": list(D), "S": S[0],
                        "low": {"id": a["id"], "Sc": a["Sc"]},
                        "high": {"id": b["id"], "Sc": b["Sc"]},
                    })

    # (b) same Sc, different D: Sc does not determine D.
    sc_domain_pairs = []
    seen = set()
    for sc in sorted(by_sc):
        ids = sorted(by_sc[sc])
        for i, ia in enumerate(ids):
            for ib in ids[i + 1:]:
                a = next(e for e in entries if e["id"] == ia)
                b = next(e for e in entries if e["id"] == ib)
                if set(a["D"]) != set(b["D"]) and (ia, ib) not in seen:
                    seen.add((ia, ib))
                    sc_domain_pairs.append({
                        "Sc": sc,
                        "left": {"id": ia, "D": a["D"]},
                        "right": {"id": ib, "D": b["D"]},
                    })

    coverage = sorted(set().union(*[set(e["Sc"]) for e in entries])) if entries else []
    orthogonal = not errors and bool(ds_scale_pairs) and bool(sc_domain_pairs) \
        and set(coverage) == SCALES
    return {
        "orthogonal": orthogonal,
        "n_entries": len(entries),
        "sc_coverage": coverage,
        "minimal_pairs_same_D_S_different_Sc": ds_scale_pairs,
        "pairs_same_Sc_different_D": sc_domain_pairs,
        "validation_errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", help="path to corpus-t6.json")
    parser.add_argument("--quiet", action="store_true",
                        help="print only the verdict line")
    args = parser.parse_args(argv)

    with open(args.corpus, "r", encoding="utf-8") as f:
        corpus = json.load(f)
    verdict = check(corpus["entries"])

    if not args.quiet:
        print(json.dumps(verdict, indent=2, ensure_ascii=False))
    print("T-6 verdict:", "ORTHOGONAL" if verdict["orthogonal"] else "NOT ORTHOGONAL")
    return 0 if verdict["orthogonal"] else 1


if __name__ == "__main__":
    sys.exit(main())
