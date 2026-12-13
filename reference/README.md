# DIA. Jurisdiction3D Reference Implementation

Python reference implementation of the algorithms in [TECH-SPEC.md](../TECH-SPEC.md):
region operations (§3), validation predicates (§5), and conflict resolution with
trace output (§6–§7). It corresponds to implementation tasks T-3 and T-4.

Standard library only; Python 3.9+.

## Conformance runner

Run the machine-readable fixtures from
[`test-vectors/conformance.json`](../test-vectors/conformance.json):

```bash
python3 run_conformance.py ../test-vectors/conformance.json
```

Exit code 0 means every vector passed. Add `--quiet` to suppress per-vector output.

## Layout

| Module | Spec section | Contents |
|---|---|---|
| `jurisdiction3d/domains.py` | §3.1.1–3.1.2 | Domain containment (`⊑`), intersection, antichain normalisation |
| `jurisdiction3d/applicability.py` | §3.1.3 | Factor conditions: membership, containment, intersection, satisfiability |
| `jurisdiction3d/authority.py` | §5.2 | Delegation chain validity `Valid`, D0 root grants, evidence weights, fail-closed `Unknown` |
| `jurisdiction3d/cascade.py` | §6 | `resolve_pair` (the cascade), `resolve` (multi-projection composition), trace `Σ` |
| `jurisdiction3d/resolver.py` | §6.5, §6.1, §7 | Record-level `Res(a, t, Snapshot, ForumPolicy)` with snapshot hashing, spillover flags, and the sealed Σ envelope |
| `jurisdiction3d/markets.py` | REGULATORY-MARKETS §15 | Regulatory Markets profile evaluators (rules RM-1…RM-5) for `test-vectors/regulatory-markets.json` |
| `jurisdiction3d/schema.py` | §10 tooling | Minimal draft 2020-12 validator for the fixture schemas |
| `jurisdiction3d/scenario.py` | §11.3 | TV-40 reference scenario evaluator |

Unit tests for the record-level resolver: `python3 -m unittest discover -s tests`.
Both fixture sets run through the same entry point:

```bash
python3 run_conformance.py ../test-vectors/conformance.json
python3 run_conformance.py ../test-vectors/regulatory-markets.json
```

## Scope

The conformance fixtures use abstracted harness inputs (pre-evaluated containment
and subset flags). The library implements the semantics behind those flags as the
spec defines them. Spec decisions SD-1…SD-5 and OI-3, OI-6, OI-8 were adopted on
2026-12-14 (TECH-SPEC §13); their behaviour is normative for this draft. The
remaining `HARNESS:` notes in the code mark choices where the specification is
still open (e.g. P1 record shapes, OI-2 mappings, TV-40 projection naming).
Fixture inputs are not themselves published protocol records.
