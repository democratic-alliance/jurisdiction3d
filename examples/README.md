# Jurisdiction3D — worked examples

Self-contained, realistic record sets resolved by the reference
implementation's record-level resolver (TECH-SPEC §6.5). Every example is one
JSON file: a signed ForumPolicy, authorities, rules, optional relationships /
`taxonomy_mappings` / `d0_grants`, one action, and the expected outcome. The
runner builds a content-addressed snapshot (§6.1), resolves the action and
checks the expectation — so the examples double as executable documentation.

Run them all:

```bash
python3 examples/run_examples.py
```

| Example | Shows | Outcome |
|---|---|---|
| [municipal-registry.json](municipal-registry.json) | Region as `D × S × Sc`, root Authority, Competent, SD-2 attestation | `Resolved` — the registry rule applies |
| [d0-privacy-oversight.json](d0-privacy-oversight.json) | SD-1 / §5.2.1: D0 competence only with an explicit, steward-issued D0Grant record | `Resolved` — grant covers `D0.privacy` |
| [crypto-passport-mapped.json](crypto-passport-mapped.json) | OI-2: regions on taxonomy v4 vs v5 joined by a `TaxonomyMapping` | `Resolved` — mapped `equivalent` pair |
| [crypto-passport-unmapped.json](crypto-passport-unmapped.json) | The same records with no mapping published: unmapped → `Unknown` → not contained (§3.1.4) | `Open(no_admissible_basis)` |
| [voluntary-community.json](voluntary-community.json) | OI-5: voluntary L2 rule under a `community_standard` Relationship; OI-4: disputed issuer passes with the `authority_status` Σ flag; cascade step 2 (mandatory beats voluntary) | `Resolved` — the mandatory L1 rule wins |

Notes:

* These are **illustrative**: the instruments and bodies are fictional, the
  record shapes are the normative ones. For machine-checked conformance see
  [`test-vectors/conformance.json`](../test-vectors/conformance.json).
* To see fail-closed behaviour live, delete the `d0_grant` from
  `d0-privacy-oversight.json` or the `taxonomy_mappings` from the mapped
  passport example and re-run: the resolution turns `Open` with the
  corresponding reason in Σ.
