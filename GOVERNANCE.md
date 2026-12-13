[Jurisdiction3D](README.md) | [DIA Stack](DIA.md) | [DIA Regulator](regulator.md) | [Regulatory Markets](REGULATORY-MARKETS.md) | [Tech Spec](TECH-SPEC.md) | [Funding](FUNDING.md) | Governance

# DIA Jurisdiction3D. Governance Notes

### Spec decisions and open items — analysis for adoption
### Version 0.1.0 — Draft · based on [TECH-SPEC](TECH-SPEC.md) v0.3.1-draft §12

This document analyses the spec decisions ([SD-n]) and open issues ([OI-n]) that
block TECH-SPEC §12 from becoming normative, and proposes adoption wording for
each. It records the reasoning; only an explicit adoption decision by the
maintainers turns a proposal here into normative text in TECH-SPEC.md, the JSON
Schema, and the conformance vectors together (TECH-SPEC §12.3 preamble).

The reference implementation in [`reference/`](reference/README.md) already
makes a harness choice for every item below, marked `HARNESS:` in the code.
Adopting a decision here makes the harness choice normative; rejecting one
requires a matching change to the implementation and its vectors.

---

## 1. Summary and recommended adoption order

| ID | Subject | Blocking impact | Proposed outcome |
|---|---|---|---|
| SD-5 | `Unknown` containment is not contained | P0 | **Adopt as proposed** |
| SD-1 | D0 competence requires an explicit `d0_grant` | P0 | **Adopt as proposed** |
| SD-4 | `Open(no_admissible_basis)` after step-0 exclusions | P0 | **Adopt as amended** (unclaimed-authority case) |
| OI-3 | Governance and publication of policy tables | P0 | **Adopt**: extend §0.5 record rules to ForumPolicy |
| OI-8 | Formal meaning and authority of Φ0 | P0 | **Adopt as amended**: typed `Phi0Record`, fail-closed |
| SD-2 | Projections are Evidence with attestation | P0 | **Adopt as amended** (attestation record, missing → fail-closed) |
| OI-6 | Cascade transitivity and order dependence | P0 | **Adopt as amended**: cycle in the preference graph → `Open` |
| SD-3 | Sandboxed expression language for rule conditions | P0 | **Adopt in two stages**: factor grammar first, CEL profile later |

Rationale for the order: from least contested (mechanical semantics already
implemented and covered by vectors) to deepest (design choices that change the
resolver's structure). The dependencies run `SD-1 ↔ OI-2`, `SD-3 ↔ OI-6`,
`OI-8 ↔ OI-3`; nothing above depends on an item later in the list.

---

## 2. Spec decisions

### SD-5 — `Unknown` is treated as not contained

**Status in the draft.** §3.1.4 defines the fail-closed rule; TV-11 covers it;
`reference/jurisdiction3d/authority.py` implements it and logs every `Unknown`
to Σ.

**Analysis.** This is the machine form of Non-Escalation (invariant 3): when
containment cannot be established, authority is not extended. The only systemic
cost is availability — unmapped taxonomy versions or opaque records produce
`Unknown` at scale and block legitimate action. The mitigations already exist:
`Unknown` MUST be logged as a finding (implemented), and the remedy for the
common cause is cross-version mapping under OI-2.

**Proposed adoption wording.** *Adopted. A containment check that cannot be
completed returns `Unknown`; `Unknown` is treated as not contained by `Valid`,
`Competent`, and `applies`, and MUST be recorded in Σ as a finding.*

### SD-1 — Root Authorities with D0 competence require a `d0_grant`

**Status in the draft.** §5.2 `root_ok`, marked [SD-1]; TV-10 covers it;
implemented in `authority.py` and `resolver.valid_authority`.

**Analysis.** Without the grant, any root authority whose region touches
`D0.*` acquires fundamental-rights competence silently — a direct violation of
invariant 4. The conformance suite and the reference implementation already
depend on it; withdrawing it would break TV-10. The residual open point is not
whether the grant is required but who may issue one; that belongs to taxonomy
stewardship (OI-2) and does not block this decision.

**Proposed adoption wording.** *Adopted. `root_ok(α)` requires
`D0 ∩ R(α).D = ∅ ∨ α.d0_grant ≠ null`. The issuance procedure for `d0_grant`
is governed by the D0 taxonomy stewardship process (OI-2).*

### SD-4 — No admissible basis after step-0 exclusions

**Status in the draft.** §6.4; TV-40 depends on it; implemented in
`resolver.resolve` under the `claimed_authority` flag.

**Analysis.** The rule prevents a silent `Resolved(∅)` where authority was
claimed but not supported — "conflict is data" applied to absent authority.
One case is left undefined: an action performed under **no claimed authority at
all**. Today that yields an empty `Resolved`, which is too quiet for the same
reason SD-4 exists.

**Proposed adoption wording.** *Adopted, with the following amendment: if a
projection's applicable set is empty because step-0 exclusions occurred and the
action was performed under a claimed authority, the projection is
`Open(no_admissible_basis)`. If no authority is claimed and no rule applies,
the projection is `Resolved(∅)` but MUST carry a Σ flag
`unattributed_action`. An unattributed action never silently closes an audit.*

### OI-3 — Governance and publication of policy tables

**Status in the draft.** §6.1 defines the ForumPolicy shape and states that
publishing the tables is how the political act becomes visible. Nothing defines
authorship, approval, or change history.

**Analysis.** Resolver output depends on `precedence_rec`, `proximity_weights`,
and Φ0, so these records need the same integrity regime as rules. The required
machinery already exists in §0.5: immutable monotonically versioned records,
canonical JSON (RFC 8785), SHA-256 content hashes, and the Σ anchoring hook
(§7.2). No new concepts are needed.

**Proposed adoption wording.** *Adopted. ForumPolicy, `precedence_rec`,
`proximity_weights`, and Φ0 records are published under the §0.5 record rules:
monotonically versioned, immutable, canonically hashed, and signed by their
forum. A resolver MUST record the policy id and version in every Σ. Publication
MAY be anchored in an append-only log per §7.2. A policy record that is
unsigned or hash-mismatched is treated as unavailable (fail-closed).*

### OI-8 — Formal meaning and authority of Φ0

**Status in the draft.** §6.3 step 1 applies Φ0; §12.2 records that its
authority is undefined. The reference implementation uses a boolean flag.

**Analysis.** This is the most sensitive point of the specification: step 1 can
exclude rules by a predicate nobody has defined, i.e. political power without a
procedure. The fix follows the pattern already adopted for D0 (SD-1): the model
*applies* a supplied definition and never defines one.

**Proposed adoption wording.** *Adopted as amended. Φ0 is supplied as a typed,
signed, versioned `Phi0Record { id, version, body_ref, issuing_body, evidence,
validity, review_route }` issued by a recognised body. The resolver applies the
predicate; it never interprets the protected core. If no usable `Phi0Record`
is available, step 1 does not pass silently: the projection returns
`Open(reason = "phi0_unavailable")`. Political ownership of Φ0 remains outside
the protocol.*

### SD-2 — Projections are classifier Evidence with attestation

**Status in the draft.** §4.3 and §4.7 state that projections are classifier
output recorded as Evidence and attested by a human or Authority. The
attestation record, the eligible attesters, and the behaviour when attestation
is missing are unspecified.

**Analysis.** The principle is sound (AI accountability, invariant 12) and
already implies a practical rule: a classifier version hash must be part of the
Evidence so that a disputed projection can be re-examined. The missing piece is
the fail-closed consequence.

**Proposed adoption wording.** *Adopted as amended. The projection set used in
resolution MUST be attested by an Evidence record that names the classifier
implementation hash, the attesting human or Authority, and the hash of the
projection set. Resolution MUST NOT run on unattested projections: the
decision is `Open(reason = "missing_attestation")` and Σ records a finding.
The forum policy defines who may attest for which action classes.*

### SD-3 — Sandboxed deterministic expression language for rule conditions

**Status in the draft.** §4.5 leaves the language unselected (candidates: CEL,
JSONLogic). The current conformance vectors (TV-13…TV-19) are covered entirely
by the factor-condition grammar of §3.1.3 (`all_of` / `any_of` over positive
factor atoms), which the reference implementation supports.

**Analysis.** The two candidates differ in what the invariant "deterministic
resolution" needs:

| Criterion | CEL | JSONLogic |
|---|---|---|
| Termination guarantee | yes (no loops) | not specified |
| Formal, portable semantics | yes | diverges across ports (coercion, operators) |
| Typing and validation | yes | no |
| Sandbox analysis | published | partial |

**Proposed adoption wording.** *Adopted in two stages. Stage 1 (now): the only
normative condition language is the §3.1.3 factor-condition grammar;
`condition.expr` MUST NOT be relied upon and resolvers that encounter it return
`Open(reason = "unsupported_condition_language")`. Stage 2 (separate decision):
a pinned, restricted CEL profile (fixed language version, no side effects,
termination guaranteed) may be adopted as the expression language. This
unblocks deterministic resolution without binding the specification to a
language before a corpus study exists.*

### OI-6 — Pairwise cascade transitivity and order dependence

**Status in the draft.** §6.6 property 8 mandates canonical pair order
`(min id, max id)` and names the known transitivity gap. The reference
implementation uses canonical order; the choice of the decisive projection in
TV-40 is marked `HARNESS:`.

**Analysis.** The cascade is pairwise; pairwise preferences can cycle
(Condorcet). With a cyclic preference relation, the winner depends on the order
in which pairs are processed — i.e. on arbitrary identifiers. Canonical order
buys repeatability (TV-30, determinism), not order-independence. Of the three
resolutions named in §12.2:

1. *Prove confluence* — false in general; not worth pursuing.
2. *Restrict admissible policies* — plausible only for narrow families;
   `specificity` plus `time` already suffice to build cycles.
3. *Detect cycles in the induced preference graph → `Open`* — deterministic,
   conservative, and consistent with "Open is a first-class result".

**Proposed adoption wording.** *Adopted as amended. Conflict pairs are
processed in canonical order. Additionally, before returning `Resolved`, the
resolver MUST check the preference relation induced over the surviving rules by
cascade steps 2–7. If that relation contains a cycle, the projection result is
`Open(reason = "preference_cycle")` with the cycle members as candidates. A
forum whose policy tables produce recurring `preference_cycle` results is
signalled to repair its tables; the protocol does not repair them.*

---

## 3. Implementation impact

| Decision | Change needed in `reference/` | New vectors |
|---|---|---|
| SD-5 | none (already normative-shaped) | TV-11 exists |
| SD-1 | none | TV-10 exists |
| SD-4 | add the `unattributed_action` flag for the unclaimed case | 1 vector |
| OI-3 | validate policy signature/hash presence in the resolver | 1–2 vectors |
| OI-8 | replace the boolean Φ0 flag with `Phi0Record` handling | 1–2 vectors |
| SD-2 | attestation check before resolution | 1 vector |
| OI-6 | preference-graph cycle detection after the cascade | 2–3 vectors |
| SD-3 stage 1 | reject `condition.expr` with `unsupported_condition_language` | 1 vector |

Each adoption should land in TECH-SPEC.md, `schemas/jurisdiction3d.schema.json`,
and the conformance vectors in the same change (§12.3 preamble), with the
`HARNESS:` notes in the reference implementation updated or removed as the
harness choices become normative.

---

## 4. Relationship to the regulatory-markets profile

The RM rules (REGULATORY-MARKETS.md §8, RM-1…RM-5) inherit these decisions:
scheme and license validity fail closed like SD-5, PoI evidence never escalates
into authority like SD-1/SD-4, and market policy tables should adopt the OI-3
publication regime once it is normative. No separate decisions are required for
the profile at this stage.
