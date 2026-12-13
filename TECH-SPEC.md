[Jurisdiction3D](README.md) | [DIA Stack](DIA.md) | [DIA Regulator](regulator.md) | Tech Spec | [Funding](FUNDING.md)

# DIA. Technical Specification

**Version:** 1.0    
**Organization:** [Democratic Alliance](https://github.com/democratic-alliance)       
**Infrastructure:** Democratic International Architecture (DIA)         
**Based on:** *Jurisdiction3D - Formal Model* v0.2, [DIA Stack](DIA.md), [Regulator Object](regulator.md), [DIA International Manifesto](README.md).            
**Status:** Approved and frozen 2026-12-14 — normative. Spec decisions SD-1…SD-5 and open issues OI-1…OI-6, OI-8 were adopted and implemented/closed on 2026-12-14 (§13); the D0 grant procedure is published (§5.2.1); the freeze checklist (§13.5) is complete. Change control follows §13.6: later changes create new record versions, never edits.      

> **L0 defines the subject.
> Jurisdiction constrains the action.
> Rules define the constraints.
> DIA proves what happened.**

---

## 0. Scope and conventions

### 0.1 Purpose

This document turns the Jurisdiction3D formal model into an implementable specification: data structures, validation predicates, the conflict-resolution function, trace and snapshot formats, proof hooks, service interfaces, and a conformance suite.

Jurisdiction3D **does not decide what is lawful, just, halal, or ethical**. It computes which rule prevails *under the policy tables a forum has published*, and it records every step so the result can be verified and challenged.

### 0.2 Normative language

The key words MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are used as in RFC 2119.

### 0.3 Spec decisions

Places where this specification goes beyond the v0.2 formal model are marked **[SD-n]** and collected in §12. SD-1…SD-5 were adopted on 2026-12-14 (§13.2); their wording is normative for this draft. Before adoption, a marked place had to be treated as proposed.

### 0.4 Architectural invariants this spec must preserve

| # | Invariant | Where enforced |
|---|---|---|
| 1 | Applicable local jurisdiction | §6.3 step 2 |
| 2 | Delegation ≠ surrender | §5.3 `Valid` |
| 3 | Non-Escalation | §5.3, §3.1.4 |
| 4 | Subject reference and explicit D0 authority | §2.1, §6.3 step 1 |
| 5 | Boundary Enforcement | §4.3 (rules apply to Actions, not Subjects) |
| 6 | Normative Pluralism | §4.2 `layer` |
| 7 | Provenance | §4.4, §4.5 |
| 8 | Auditability | §6.5, §7 |
| 9 | Contestability | §4.9, §6.6 |
| 10 | Minimal Authority | §5.5 |
| 11 | Privacy | §8 |
| 12 | AI Accountability | §4.7, §4.10 |

### 0.5 Encoding and identifiers

- **Serialization:** JSON (RFC 8259). Implementations MAY offer YAML for authoring but MUST canonicalize to JSON before hashing.
- **Canonicalization:** JSON Canonicalization Scheme (RFC 8785).
- **Hash:** SHA-256, written `sha256:<hex>`.
- **Time:** RFC 3339 UTC timestamps. Validity intervals are half-open `[from, to)`; `to: null` means open-ended.
- **Identifiers:** opaque, globally unique strings with a type prefix, e.g. `auth:…`, `rule:…`, `obj:…`, `sub:…`, `ev:…`, `rel:…`, `act:…`, `dec:…`, `chal:…`. A Subject identifier MUST be a DID or a pairwise pseudonymous identifier (§8.4). It MUST NOT be a national ID number.
- **Versioning:** every Rule, Authority, taxonomy and policy table carries a monotonically increasing integer `version`. A new version is a new immutable record. Records MUST NOT be edited in place.

---

## 1. Layer model recap

Jurisdiction3D answers three independent questions about every norm:

| Question | Symbol | Type |
|---|---|---|
| Where does the competence lie? | `J = (D, S, Sc)` | position in space 𝒥 |
| What kind of source of authority is it? | `λ ∈ {1, 2, 4, 5}` | stack layer |
| When is it valid? | `V = [t0, t1)` | interval |

- `λ` is the DIA stack layer: 1 Local Jurisdiction, 2 Contract, 4 Protocol/DAO, 5 Application/Organization. The value 3 is reserved (§13.5, OI-5): religious and ethical norms are not a stack layer but a Relationship kind (§4.6).
- **L0 is not a value of λ.** The Subject is not a source of norms. L0 is the reference point for a Relationship. `D0` is the fundamental-rights domain taxonomy root; it is not a personal layer and does not itself establish immunity from mandatory law.
- Time is **not** an axis of 𝒥 in this version (§12, OI-7).

---

## 2. The jurisdiction space 𝒥

𝒥 = Dom × App × Scl.

### 2.1 Axis D — Dom (domain taxonomy)

Dom is a **forest** with three fixed roots:

```text
D0  Fundamental rights      D0.privacy, D0.liberty, D0.bodily-integrity, …
D1  Institutions            D1.courts, D1.registration, D1.elections, D1.defence, …
D2  Economy and resources   D2.finance.crypto, D2.property, D2.labour, D2.communications, …
```

**Representation.** A domain is a dotted path. `d ⊑ d'` ("d is a sub-domain of d'") holds iff `d'` is a prefix of `d` at a segment boundary.

```text
D2.finance.crypto ⊑ D2.finance          true
D2.finance        ⊑ D2.finance.crypto   false
D2.finance        ⊑ D2.property         false
D2.finance        ⊑ D0                  false
```

**Rules.**

1. Closure is **downward only**. Competence over `D2.finance` covers `D2.finance.crypto`, never a sibling, never a different root.
2. D0, D1 and D2 are never nested in one another.
3. A taxonomy is a published, versioned artifact: `{ taxonomy_id, version, nodes[], issuer, hash }`. Every Region, Rule and Authority MUST reference the taxonomy version it uses. Comparing records across taxonomy versions requires an explicit, published mapping; otherwise the comparison result is `Unknown` (treated as *not contained*, §3.1.4).

**D0 default (Invariant 4).**

- A **delegated** Authority (`parent ≠ null`) can only hold D0 competence if its parent holds it (follows from containment).
- A **root** Authority whose D component includes any `D0.*` path MUST carry a `d0_grant` reference: the evidence record of the legitimate normative process (statute, treaty, court order) that grants it. Without `d0_grant`, such an Authority is invalid. **[SD-1]**
- D0 is not immunity from mandatory law. L1 may hold explicit D0 powers. The point is that D0 powers are never implicit.

**Stewardship and cross-version mapping (§13.5, OI-2 — adopted).**

1. **Steward.** Each taxonomy names its steward: a mapping authority
   (`{ taxonomy_id, version, nodes[], issuer, hash, steward: "obj:…",
   d0_grant_procedure: "ref:… | null" }`). The steward publishes mappings
   between versions and maintains the `d0_grant` issuance procedure for the
   `D0` branch (§5.2.1; §13.2, SD-1). The steward decides identifiers; the steward
   never decides legal questions.
2. **Mapping record.** Cross-version containment is governed by a versioned,
   signed `TaxonomyMapping`:

```json
{
  "id": "map:…",
  "version": 1,
  "from": { "taxonomy_id": "…", "version": 1 },
  "to":   { "taxonomy_id": "…", "version": 2 },
  "pairs": [ { "a": "D2.finance", "b": "D2.finance", "relation": "equivalent" } ],
  "issuer": "obj:…",
  "hash": "sha256:…"
}
```

   `relation ∈ { equivalent, narrower, wider, disjoint }`, where `a` sits in
   the `from` taxonomy and `b` in the `to` taxonomy; `narrower` means
   `a ⊑ b`. Containment across versions uses the mapping: `d ⊑ o` holds iff a
   mapped pair relates them with `equivalent` or `narrower` (in either
   orientation); a mapped `wider` or `disjoint` relation is a definite *not
   contained*; an unmapped pair is `Unknown` — treated as not contained
   (§3.1.4) and logged. Within one taxonomy version the prefix rules above
   apply unchanged.
3. **Compatibility policy.** Within a major version, changes are **additive
   only**: a new taxonomy version MUST NOT redefine an existing `⊑` relation
   between nodes that exist in both versions (it MAY add leaves and MUST NOT
   reparent published nodes). A major version MAY redefine and MUST ship with
   a mapping to its predecessor. A version that violates additivity is
   unusable for containment against its predecessor: implementations return
   `Unknown` rather than trust a redefined relation.
4. **Stewardship governance.** Taxonomy and mapping records are published
   under the §0.5 record rules and the §13.6 policy process (author, governing
   body, publisher); the mapping authority per taxonomy is named in the
   taxonomy record.

### 2.2 Axis S — App (applicability space)

`S` is the set of contexts to which a norm applies. For machine checking, S MUST be given in **structured form**:

```json
{
  "subject_classes": ["legal_entities"],
  "factor_condition": { "any_of": ["establishment", "effects"] }
}
```

**Connecting factors** (closed set K):

```text
territory, nationality, residence, establishment, place_of_performance,
effects, consent_choice, membership, account, protocol_address
```

**Semantics.** A context `u` satisfies `S` iff the acting or affected subject belongs to at least one listed subject class **and** `factor_condition` evaluates to true for the factors holding in `u`. A factor condition is a Boolean expression over the closed set `K`, using `any_of` (disjunction) and `all_of` (conjunction). Each operator MUST have a non-empty array of factor names or nested factor conditions; a leaf is one factor name. For example, `any_of: [territory, effects]` means either factor suffices, while `all_of: [territory, effects]` requires both.

`subject_classes` retains its existing meaning: the listed classes are alternatives, and a context matches if its subject class is covered by at least one listed class in the published lattice.

Factor atoms are Boolean predicates (whether a connecting factor holds); this grammar does not express mutually exclusive values such as `territory = UA` versus `territory = CA`. Such qualified predicates require a later extension and MUST be treated as opaque until then.

**Subject-class lattice.** Subject classes are drawn from a published, versioned lattice with a declared subsumption order (e.g. `natural_persons ⊑ all_subjects`, `legal_entities ⊑ all_subjects`). `⊑` here is the lattice order.

The published lattice record is `{ id, version, classes[], subsumption[], issuer, hash }`. Each `subsumption` entry is `{ subclass, superclass }`; the relation MUST be acyclic. A Region's class names MUST resolve in the lattice version named by the Snapshot. An absent class or unresolved lattice makes containment `Unknown`.

**Containment (sound, not complete):**

```text
S1 ⊆ S2  if every context satisfying S1 also satisfies S2
```

The class check uses the lattice: every class in S1 must be `⊑` some class in S2. The factor check is Boolean implication `factor_condition(S1) ⇒ factor_condition(S2)`. Because K is finite and closed, implementations can decide implication by evaluating both expressions over all `2^|K|` truth assignments. If a future taxonomy or predicate makes implication undecidable, return `Unknown` ( §3.1.4); do not approximate it as true.

**Opaque predicates.** An implementation MAY accept free-form predicates for S, but a Region with an opaque S has `containment = Unknown`, which is treated as **not contained** (fail-closed, §3.1.4). Opaque S is therefore unusable as a delegated Authority or Rule region. It is allowed only for informational records.

> "Authoritarian" or "transitional" counterparties are **not** part of S. Recognition is a property of the Authority (`status`, §4.4).

### 2.3 Axis Sc — Scl (scale)

```text
0 micro (contract parties, family, small community)
1 local (municipality, region of one state)
2 cross-border (more than one L1 jurisdiction)
3 global (universal protocols and treaties)
```

A norm's Sc is the **highest level at which it claims to act or is enforced**. Representation: a set of integers from `{0,1,2,3}`, normalised to a sorted list. Containment is set inclusion.

### 2.4 Region and projections

A **Region** is a box:

```text
R = D × S × Sc ⊆ 𝒥
```

```json
{
  "taxonomy": { "id": "dom-taxonomy", "version": 4 },
  "D":  ["D2.finance.crypto"],
  "S":  { "subject_classes": ["legal_entities"], "factor_condition": { "any_of": ["establishment"] } },
  "Sc": [1]
}
```

An **Action projection** is a point:

```text
j = (d, u, sc)
d ∈ Dom,  u = { subject_classes[], factors_holding[] },  sc ∈ Scl
```

Membership `j ∈ R` holds iff all three hold:

1. `d ⊑ d'` for some `d' ∈ R.D`;
2. `u` satisfies `R.S` (§2.2);
3. `sc ∈ R.Sc`.

**Operations** (all componentwise; see §5.1 for algorithms):

- `R1 ⊆ R2`: containment.
- `R1 ∩ R2`: intersection, itself a Region. Empty intersection means no collision is possible.
- Empty-D check: a Region with `D = []` is empty.

---

## 3. Core algorithms

### 3.1 Region operations

#### 3.1.1 D containment

```text
D1 ⊆ D2  ⇔  ∀ d ∈ D1 : ∃ d' ∈ D2 : d ⊑ d'
```

#### 3.1.2 D intersection

```text
D1 ∩ D2 = { d1 | d1 ∈ D1, ∃ d2 ∈ D2: d1 ⊑ d2 } ∪ { d2 | d2 ∈ D2, ∃ d1 ∈ D1: d2 ⊑ d1 }
```

then remove duplicates and any element that is a strict sub-domain of another element in the result (antichain normalisation).

#### 3.1.3 S and Sc

- `S1 ∩ S2`: class set = pairwise meets in the lattice; factor condition = `{ "all_of": [factor_condition(S1), factor_condition(S2)] }`. Normalize only with equivalence-preserving Boolean rewrites. If the class meet is empty, the intersection is empty. Since the current factor grammar contains only positive predicates, any well-formed factor condition is satisfiable when all its referenced factors hold.
- `Sc1 ∩ Sc2`: set intersection.

**Examples.** Let `S_A` require a legal entity and `territory`, and `S_B` require a legal entity and `effects`. A context where both factors hold satisfies both regions, so their intersection has `factor_condition: { "all_of": [ { "any_of": ["territory"] }, { "any_of": ["effects"] } ] }`; it is not empty. The intersection of `territory` and `nationality` likewise remains the conjunction of both conditions: it is satisfiable when both hold, even though the factor names differ. The current grammar does not express values such as `territory = UA`; those examples must not be encoded as bare factors.

For multiple alternatives, intersecting `(territory OR effects)` with `(residence OR establishment)` yields `(territory OR effects) AND (residence OR establishment)`. A context with `territory` and `residence` satisfies this intersection; a context with only `territory` does not.

#### 3.1.4 Fail-closed rule

Any containment check that cannot be completed (opaque S, unmapped taxonomy versions, missing lattice) returns `Unknown`. `Unknown` MUST be treated as **not contained** by `Valid`, `Competent` and `applies`, and MUST be logged to Σ. A system MUST NOT turn `Unknown` into `true`.

This is the machine form of Non-Escalation: when in doubt, authority is not extended.

### 3.2 Reference pseudocode

```python
def contains_D(D_outer, D_inner):
    return all(any(is_sub(d, o) for o in D_outer) for d in D_inner)

def region_contains(R_outer, R_inner, ctx):
    if not same_taxonomy_or_mapped(R_outer, R_inner, ctx):
        return Unknown
    if not contains_D(R_outer.D, R_inner.D):
        return False
    if S_contains(R_outer.S, R_inner.S, ctx.lattice) is not True:
        return False                         # includes Unknown -> fail closed
    return set(R_inner.Sc) <= set(R_outer.Sc)

def in_region(j, R, ctx):
    d, u, sc = j
    return (any(is_sub(d, o) for o in R.D)
            and satisfies(u, R.S, ctx.lattice)
            and sc in R.Sc)
```

---

## 4. Data model

All types are immutable records once published. Field names are normative.

### 4.1 Subject

```json
{ "id": "sub:…", "did": "did:…", "attributes": { } }
```

A natural person. Legal entities, accounts, wallets and credentials are **Objects**, linked to the Subject through Relationships (Invariant: *no Object is the Subject*). `attributes` is a commitment container (§8): it MAY hold hashes or commitments rather than clear values.

### 4.2 Object

```json
{
  "id": "obj:…",
  "kind": "State | Court | Contract | Community | Protocol | DAO | Organization | Application",
  "layer": 1,
  "name": "…"
}
```

`layer` is λ ∈ {1, 2, 4, 5}; the value 3 is reserved and MUST NOT be assigned to new rules (§13.5, OI-5). **Regulator** is an authority-bearing role, not an Object kind: an Object exercises that role when it holds an Authority record (§4.4; see `regulator.md`).

### 4.3 Action

```json
{
  "id": "act:…",
  "actor": "sub:…",
  "act_type": "…",
  "target": "…",
  "time": "2026-10-14T00:00:00Z",
  "context": { },
  "projections": [
    { "d": "D2.communications", "u": { "subject_classes": [], "factors_holding": [] }, "sc": 2 }
  ]
}
```

- `projections` has **at least one** element.
- Rules act on Actions at the boundary where intention becomes externally relevant (Invariant 5). **No Rule, Authority or protocol primitive may take the Subject itself (the L0 reference point) as its target.**
- The projections are produced by a *classifier*. A classifier MAY be an AI system, but its output is **Evidence** (§4.7), not a Decision. A human or Authority attests the projection set that is used in resolution. **[SD-2]**

### 4.4 Authority

```json
{
  "id": "auth:…",
  "version": 1,
  "holder": "obj:…",
  "source": "statute | treaty | delegation | contract | membership | protocol_governance | court_order",
  "source_evidence": ["ev:…"],
  "parent": "auth:… | null",
  "R_de_jure":  { "…Region…" },
  "R_de_facto": { "…Region…" },
  "powers": ["create_rule", "interpret", "supervise", "certify", "sanction", "adjudicate"],
  "limits": [ ],
  "V": { "from": "2025-01-01T00:00:00Z", "to": null },
  "revocable": true,
  "status": "recognized | partially_recognized | disputed | effective_control_only",
  "status_evidence": ["ev:…"],
  "review_mechanism": "ref:… | null",
  "d0_grant": "ev:… | null",
  "provenance_hash": "sha256:…"
}
```

**Derived values.**

```text
R(α)   := R_de_jure(α)             -- Competent, Valid, applies always use de jure
Gap(α) := R_de_facto(α) ∖ R_de_jure(α)
```

**Status and Gap are recorded, not adjudicated.** Recognition is a normative question for a recognising forum. The model writes the discrepancy to Σ; it does not resolve it.

The mapping to `regulator.md`'s ten questions:

| `regulator.md` question | Field |
|---|---|
| Who is the regulator | `holder` |
| What authority | `powers` |
| Where / scope | `R_de_jure` |
| When | `V` |
| Why | `source`, `source_evidence` |
| Which rules | Rules with `issuer = id` |
| What powers | `powers` |
| What limitations | `limits` |
| Review / appeal / termination | `review_mechanism`, `revocable` |
| Who is regulated | Relationships where `authority = id` |

### 4.5 Rule

```json
{
  "id": "rule:…",
  "version": 3,
  "issuer": "auth:…",
  "R_r": { "…Region…" },
  "modality": "O | P | F",
  "act_pattern": { "act_type": "…", "target": "…" },
  "condition": { "expr": "…" },
  "mandatory": true,
  "layer": 1,
  "V": { "from": "…", "to": null },
  "provenance_hash": "sha256:…"
}
```

- `modality`: O = obligation, P = permission, F = prohibition.
- `condition` is a side-effect-free expression in a published, versioned, sandboxed language (candidates: CEL, JSONLogic). Evaluation MUST be deterministic and terminate. **[SD-3]**
- **Competence (ultra vires check):**

```text
Competent(r) ⇔ R_r ⊆ R(issuer(r))  ∧  V(r) ⊆ V(issuer(r))
```

### 4.6 Relationship

```json
{
  "id": "rel:…",
  "subject": "sub:…",
  "object": "obj:…",
  "authority": "auth:…",
  "kind": "membership | contract | religious_ethical | community_standard | protocol_governance | organizational | …",
  "rules": ["rule:…"],
  "R_rel": { "…Region…" },
  "V": { "from": "…", "to": null },
  "state": "proposed | active | suspended | terminated | challenged | disputed",
  "role": "party | affected",
  "collision_clause": "ref:… | null"
}
```

Implements the DIA chain: Subject → Object → Relationship → Scope → Source of authority → Rights/obligations → Validity conditions.

- `kind`: what binds the Subject is the relationship itself. Canonical kinds include `religious_ethical` and its siblings (OI-5, §13.5): a norm of religious or ethical character is issued by an authority at λ2 or λ5 under a Relationship of the corresponding kind, which carries the consent evidence (§6.3 step 0) and the collision clause (step 7). There is no λ3.

- `role = affected`: the Subject bears consequences of actions taken under the Relationship without being a party. It gives no party rights, but (i) the `effects` factor on axis S applies, and (ii) it grants standing to Challenge (§4.9).
- `state = disputed`: the *existence* of the relationship is contested (e.g. whether a party actually uses a given service). Its rules do not disappear; they pass through the cascade with a flag.
- `collision_clause`: for λ ≥ 2 relationships, the explicit voluntary hierarchy used by cascade step 7.

### 4.7 Evidence

```json
{
  "id": "ev:…",
  "claim": "…",
  "claim_type": "identity | authority | consent | event | rule_version | delegation | revocation",
  "issuer": "obj:… | sub:…",
  "time": "…",
  "proof": { "type": "signature | merkle_path | zk_proof | attestation", "data": "…" },
  "disclosure": "full | selective | commitment_only",
  "weight_class": "cryptographic | institutional | public_party_statement | anonymous_attribution",
  "interested": false,
  "links": ["ev:…"]
}
```

**Evidence ≠ Decision.** Evidence supports claims; it has no normative effect by itself.

**Weight rules.**

| `weight_class` | May build authority chains / competence? | Logged in Σ? |
|---|---|---|
| `cryptographic` | Yes | Yes |
| `institutional` | Yes | Yes |
| `public_party_statement` | **No**: claim only | Yes |
| `anonymous_attribution` | **No**: claim only | Yes |

`interested = true` (issuer is a party to the dispute) lowers weight but never removes the record.

**Evidence needed:**

- `Valid(α)`, `Competent(r)` and any delegation proof: `cryptographic` or `institutional`.
- Voluntary rules (λ ≥ 2): evidence of `consent`.
- **AI-produced analysis** is `Evidence` with `issuer` = the AI system's Object and is never a Decision (Invariant 12).

### 4.8 Decision

```json
{
  "id": "dec:…",
  "action": "act:…",
  "applicable": ["rule:…"],
  "conflicts": [{ "r1": "rule:…", "r2": "rule:…", "projection": 0 }],
  "result": "Resolved | Open",
  "evidence": ["ev:…"],
  "issuer": "auth:…",
  "procedure": "ref:…",
  "trace": "sigma:…",
  "challenges": ["chal:…"],
  "state": "final | challenged"
}
```

`issuer` MUST be an Authority. A system output that is not issued by an Authority is a *computation record* (a resolution report), never a Decision (Invariant 12). A Decision with an open Challenge has `state = challenged`.

### 4.9 Challenge

```json
{
  "id": "chal:…",
  "target": { "type": "Evidence | Authority | Rule | Decision", "id": "…" },
  "ground": "…",
  "filed_by": "sub:… | obj:…",
  "standing": "party | affected | representative",
  "time": "…",
  "status": "filed | accepted | rejected | withdrawn | upheld"
}
```

Challenges are part of the record. They are appended, never deleted. `representative` standing covers a state or body acting for affected Subjects.

### 4.10 Resolution report (non-normative record)

The output of `Res` is a **report**, not a Decision. It carries the result, the trace Σ and the snapshot hash. A Decision may *adopt* a report by reference.

---

## 5. Validation predicates

### 5.1 Region containment and intersection

As in §3. All implementations MUST return `Unknown` where §3.1.4 requires it.

### 5.2 Delegation chain

```text
Valid(α) ⇔
    parent(α) = null  ?  root_ok(α)
                      :  R(α) ⊆ R(parent)  ∧  P(α) ⊆ P(parent)  ∧  V(α) ⊆ V(parent)
                         ∧  Valid(parent)  ∧  ¬revoked(α)
                         ∧  ∃ ev ∈ delegation_evidence(α): weight_class ∈ {cryptographic, institutional}

root_ok(α) ⇔ α.source ∈ ForumPolicy.root_sources
             ∧ ∃ ev ∈ source_evidence(α): weight_class ∈ {cryptographic, institutional}
             ∧ (D0 ∩ R(α).D = ∅  ∨  α.d0_grant ≠ null)         -- [SD-1]
```

- `root_sources` is a **forum policy** parameter. Default: every `source` value except `delegation`.
- Cycle in the parent chain → `Valid = False`, logged.
- Chain depth limit: forum policy, default 16.

#### 5.2.1 The D0 grant procedure (§13.5, OI-2d)

`d0_grant` carries a **D0Grant record** — a versioned, signed record under the
§0.5 rules. The field is no longer a bare evidence reference; see the
migration note below.

```json
{
  "id": "grant:d0:…",
  "version": 2,
  "lifecycle": "draft | approved | active | superseded | revoked",
  "grantee": "auth:…",
  "taxonomy": { "taxonomy_id": "…", "version": n },
  "domains": ["D0.privacy", "D0.bodily-integrity"],
  "basis": "statute | treaty | court_order",
  "basis_evidence": ["ev:…"],
  "approved_by": "obj:…",
  "approval_evidence": ["ev:…"],
  "validity": { "from": "…", "to": "… | null" },
  "change_log": [ { "version": 2, "summary": "…", "time": "…" } ],
  "hash": "sha256:…"
}
```

**Who may issue.** The **steward of the `D0` branch** of the taxonomy version
the grantee's Region references (§2.1 rule 1 — the taxonomy record's
`steward: "obj:…"`). The steward issues; the steward never decides legal
questions: the grant only certifies that the named legitimate normative
process exists.

**Required evidence.** `basis` names the legitimate normative process —
`statute`, `treaty`, or `court_order`, the same closed set as the §5.2 root
sources — and `basis_evidence` MUST contain at least one §4.7 record with
`weight_class ∈ {cryptographic, institutional}`. Approval by the steward is
recorded in `approved_by`/`approval_evidence` (the §13.6 lifecycle applies:
`draft` is never read; `active` is the only state a resolver treats as
available; `superseded`/`revoked` are unavailable).

**Revocation.** A grant is revoked or narrowed by publishing a new immutable
version with `lifecycle: "revoked"` (or a narrower `domains` list as a new
`active` version). Revocation MAY be urgent but MUST be a signed, anchored
record — never a silent edit (§13.6.4). Revocation never invalidates past
resolutions; it binds from its `validity.from` (or revocation time) forward.

**Resolver checks (fail-closed, in order).** A root Authority with D0
competence is `Valid` only if its grant passes:

1. `lifecycle = active` → else `d0_grant_unavailable`;
2. `grantee` names the Authority → else `d0_grant_mismatch`;
3. every `D0.*` path in `R(α).D` is covered by `domains` (`d ⊑ g`) → else
   `d0_grant_scope_mismatch`;
4. `as_of` ∈ `validity` → else `d0_grant_not_in_force`;
5. `basis` ∈ {statute, treaty, court_order} with sufficient
   `basis_evidence` → else `d0_grant_unsupported`.

Every failure is `Valid = False` with the reason logged to Σ. A resolver
MUST NOT fall back to treating a bare evidence reference as a grant.

**Migration.** Records that carry `"d0_grant": "ev:…"` (a bare reference)
MUST migrate to the record form before the schema 1.0 freeze; the reference
implementation treats a non-record value as fail-closed
(`d0_grant_malformed`). Snapshots MAY carry a `d0_grants` list of the
records they resolve against.

### 5.3 Rule competence

`Competent(r)` as in §4.5. Rules with `Competent = False` are *excluded* at cascade step 0 and logged with their reason.

### 5.4 Spillover and Gap

```text
Spillover(α, a)  ⇔  ∃ i : j_i(a) ∉ R(α)         -- the action reaches outside α's de jure region
Gap(α) ≠ ∅                                         -- α can act in places where its authority is not sourced
```

Neither invalidates the action automatically. Both MUST be written to Σ and give grounds for a Challenge. Whether an effect is ultra vires is decided by the body named in `review_mechanism`.

### 5.5 Minimal Authority check

A requested grant `G` against a role `Req` passes iff `Req.R ⊆ G.R` and `Req.P ⊆ G.P`. Implementations SHOULD expose the **difference** `G ∖ Req` so that excess authority can be removed (Invariant 10).

### 5.6 Applicability

```text
applies(α, a, t, i) ⇔ j_i(a) ∈ R(α) ∧ t ∈ V(α)
```

---

## 6. Conflict resolution

### 6.1 Inputs

```text
Res(a, t, Snapshot, ForumPolicy) → Resolved(R*, Σ) | Open(Candidates, Route, Σ)
```

#### Snapshot

A frozen, content-addressed view of every record the computation can read:

```json
{
  "snapshot_id": "snap:…",
  "as_of": "2026-10-14T00:00:00Z",
  "roots": {
    "rules": "sha256:…",
    "authorities": "sha256:…",
    "evidence": "sha256:…",
    "relationships": "sha256:…",
    "taxonomy": "sha256:…",
    "subject_lattice": "sha256:…",
    "forum_policy": "sha256:…"
  },
  "hash": "sha256:…"
}
```

Each root is a Merkle root over the canonical JSON of the corresponding record set. `Res` MUST NOT read anything outside the Snapshot.

#### ForumPolicy

The political parameters of the forum. They are **not truths of the model**; different forums may publish different ones. They are signed, versioned records:

```json
{
  "id": "policy:…",
  "version": 1,
  "forum": "obj:…",
  "root_sources": ["statute", "treaty", "court_order", "contract", "membership", "protocol_governance"],
  "phi0": "ref:…",
  "precedence_rec": [ { "over": "…", "under": "…" } ],
  "proximity_weights": { "territory": , "residence": 0.2, "effects": 0.2, "…": 0.0 },
  "max_chain_depth": 16,
  "dispute_mechanism": "ref:… | null",
  "recognition_rules": {
    "statuses": [
      { "status": "partially_recognized", "layers": [1, 2], "powers": ["interpret"],
        "min_status_evidence_weight": "institutional" }
    ],
    "appeal_route": "ref:appeal | null"
  },
  "status_handling": "flag"
}
```

- **Φ0** (`phi0`): the protected-core definition, supplied by a recognised body (e.g. a constitutional court or treaty). The model **applies** Φ0 and never defines it.
- **≻_rec**: a set of recognised precedence norms (treaties, conflict-of-laws rules, jurisdiction clauses).
- **`recognition_rules`** (OI-4, §13.5): which non-`recognized` statuses the forum admits, for which rule layers and issuer powers, with the required status-evidence weight and the appeal route. Absent, the default is permissive: every status passes the cascade with a Σ flag (§6.3 note 2). A forum MAY restrict, never upgrade.
- **`proximity_weights`**: weights `w_k` per connecting factor.

> A forum's choice of these tables is itself a political act. Publishing them is how that act becomes visible.

### 6.2 Applicable rules and conflict

For projection `i`:

```text
A(a,t,i) = { r ∈ Snapshot.rules |
             Competent(r) ∧ Valid(issuer(r))
           ∧ j_i(a) ∈ R_r ∧ t ∈ V(r) ∧ φ_r(a) }

Conflict(r1, r2, a, i) ⇔ r1, r2 ∈ A(a,t,i) ∧ modalities incompatible for act(a)
    incompatible: (O, F), (P, F), or (O, O) with mutually exclusive content
```

Each projection runs through the cascade separately. Rules of different projections never conflict with each other (they sit at different points of 𝒥); the final result combines the projection results (§6.4).

### 6.3 The cascade

For each conflicting pair, steps are applied in order. The **first step that yields a single winner ends the pair.** Every step is written to Σ.

| # | Step | Rule | Data source |
|---|---|---|---|
| 0 | Admissibility | Exclude rules without competence (de jure), with invalid chain, without sufficient-weight delegation evidence, or (voluntary rules) without consent evidence. Flag spillover on projections outside `R(issuer)`. | `Valid`, `Competent`, Evidence weights |
| 1 | D0 core | Exclude rules that violate the protected core defined by Φ0. | `phi0` |
| 2 | Mandatory over voluntary | A mandatory L1 rule (`mandatory = true`) beats rules of layers λ ≥ 2. | Invariant 1 |
| 3 | Recognised precedence | Apply explicit seniority norms: treaties, conflict-of-laws, jurisdiction clauses. | `precedence_rec` |
| 4 | Proximity | Between different L1 jurisdictions: `π(r,a) = Σ_k w_k · [factor k holds for r in a]`. Strictly higher π wins. | `proximity_weights` |
| 5 | Specificity (*lex specialis*) | Strictly narrower D wins; if D is equal, strictly narrower S wins. | `⊑`, `⊆` |
| 6 | Time | Same issuer and same region: later version wins; **no retroactivity**. | `V(r)` |
| 7 | Voluntary hierarchy | For λ ≥ 2: the explicit collision clause in the Relationship. | `Relationship.collision_clause` |
| 8 | Open | No step yields a winner: result is `Open`, routed to `dispute_mechanism`. | `review_mechanism` |

**Notes.**

1. Step 1 does not decide *what* D0 contains. It applies a Φ0 supplied by a recognised body.
2. Rules from Authorities with `status ≠ recognized` are **not discarded automatically**. They pass through with a flag; recognition is the forum's decision.
3. A `disputed` Relationship passes through with a flag. If the outcome depends on whether it exists and no sufficient-weight Evidence is available, the result is `Open`, never an assumption in favour of either party.
4. Step 3's `precedence_rec` MUST be acyclic. A cycle returns `Open` before any pair is processed.

### 6.4 Result composition and the unattributed case

- **Resolved** is returned only if every projection resolves **and** the projection results are compatible (no `Conflict` relation across projections for the same `act_type`/`target`).
- Otherwise `Open`, naming the problematic projection.
- **Unattributed action [SD-4].** If a projection has `A = ∅` **because** candidate rules were excluded at step 0 (spillover, invalid chain, insufficient evidence), and the action was performed under a claimed authority, the projection result is `Open` with `reason = "no_admissible_basis"`, not `Resolved(∅)`. An empty result is allowed only when no rule was excluded for these reasons.

### 6.5 Reference algorithm

```python
def resolve(a, t, snap, policy):
    results, trace = [], []
    if not acyclic(policy.precedence_rec):
        return Open(candidates=[], reason="cyclic_precedence", route=policy.dispute_mechanism,
                    trace=trace, snapshot=snap.hash)

    for i, j in enumerate(projections(a)):
        excluded = []
        A = []
        for r in snap.rules:
            ok, why = admissible(r, j, t, a, snap, policy)         # step 0
            (A if ok else excluded).append(r if ok else (r, why))
        trace += log_step0(i, A, excluded)                          # includes spillover flags

        A = [r for r in A if not violates_core(r, policy.phi0)]     # step 1
        trace += log_step1(i, A)

        if not A and any_excluded_for_authority(excluded):          # SD-4
            return Open(candidates=excluded, reason="no_admissible_basis",
                        proj=i, route=policy.dispute_mechanism, trace=trace, snapshot=snap.hash)

        result = set(A)
        for (r1, r2) in canonical_order(conflict_pairs(A, a, j)):   # sorted by (min id, max id)
            winner = None
            for step in (mandatory_over_voluntary, recognised_precedence,
                         proximity, specificity, temporal, voluntary_hierarchy):
                winner = step(r1, r2, a, j, snap, policy)           # r1 | r2 | None
                trace.append(log(i, step.__name__, r1, r2, winner))
                if winner:
                    break
            if winner is None:
                return Open(candidates=(r1, r2), proj=i, route=policy.dispute_mechanism,
                            trace=trace, snapshot=snap.hash)        # step 8
            result.discard(r2 if winner is r1 else r1)
        results.append(result)

    if not compatible(results):
        return Open(candidates=results, route=policy.dispute_mechanism,
                    trace=trace, snapshot=snap.hash)
    return Resolved(union(results), trace=trace, snapshot=snap.hash)
```

### 6.6 Properties an implementation MUST satisfy

1. **Determinism.** Same `(a, t, Snapshot, ForumPolicy)` → same result and same Σ (byte-identical after canonicalization).
2. **No silent choice.** `Open` is a first-class result ("conflict is data").
3. **Auditability.** Σ lists every step, every evidence reference and every rule version.
4. **Contestability.** Every step can be targeted by a Challenge (§4.9).
5. **Non-normativity.** `Res` computes which rule prevails *under the forum's tables*. It does not decide what is just.
6. **Evidence weight.** Claims without sufficient-weight Evidence never build an authority chain. If an outcome depends on them, the result is `Open`.
7. **Multi-projection.** `Resolved` requires all projections resolved and compatible.
8. **Order stability.** Conflict pairs are processed in canonical order. See OI-6 for the known transitivity gap.

---

## 7. Trace Σ

### 7.1 Format

```json
{
  "sigma_id": "sigma:…",
  "action": "act:…",
  "as_of": "2026-10-14T00:00:00Z",
  "snapshot": "sha256:…",
  "policy": { "id": "policy:…", "version": 1 },
  "entries": [
    {
      "n": 1,
      "projection": 0,
      "step": "admissibility",
      "inputs": [{ "rule": "rule:…", "version": 3 }],
      "outcome": "excluded",
      "reason": "spillover | no_competence | invalid_chain | insufficient_evidence | no_consent",
      "evidence": ["ev:…"],
      "flags": ["authority_status:disputed"]
    }
  ],
  "findings": [
    { "type": "gap", "authority": "auth:…", "region": { } },
    { "type": "missing_review_mechanism", "authority": "auth:…" },
    { "type": "unverifiable_rule_version", "rule": "rule:…" }
  ],
  "result": "Resolved | Open",
  "hash": "sha256:…"
}
```

### 7.2 Requirements

- Σ MUST be append-only during a computation and immutable afterwards.
- Σ MUST contain **version and hash** for every rule it mentions (Invariant 7).
- `findings` records *absences that matter*: a missing review mechanism, a missing version history, an unverifiable change. An absence is a finding, not a verdict.
- Σ SHOULD be anchored: its hash MAY be published to an append-only log. The anchoring service is outside this spec.

---

## 8. Privacy and proof hooks

Principle: **maximum verifiability with minimum necessary disclosure** (Invariant 11). Mechanisms are implementation-agnostic. The statements below define *what* must be provable.

### 8.1 Disclosure levels

`full` / `selective` / `commitment_only` (field on Evidence). A verifier MAY demand a higher level only if the forum policy for that verification type allows it.

### 8.2 Provable statements

| ID | Statement | Reveals | Hides |
|---|---|---|---|
| P1 | `R_child ⊆ R_parent` | the fact of containment | the regions themselves (optional) |
| P2 | `Valid(α)`: a chain exists to a root source | root identity and chain length bounds | intermediate holders (optional) |
| P3 | `j(a) ∈ R(α)` | membership | context `u(a)` |
| P4 | `t ∈ V(α)` | membership | exact validity bounds |
| P5 | `rule_version(r)` is `v` at time `t` | version and hash | rule body (optional) |
| P6 | Consent evidence exists for `(σ, rule)` | existence | content of consent |
| P7 | `α` is not revoked at `t` | non-revocation | revocation list |

Implementations MAY use zero-knowledge proofs, Merkle proofs, selective-disclosure credentials or cryptographic commitments. A forum policy names the accepted proof suites.

### 8.3 Commitments

Regions SHOULD be committable: each component (D set, S pair, Sc set) hashed with a per-record salt into a Merkle tree so that P1/P3 can be proven against a published root.

### 8.4 Subject pseudonymity

- Subject identifiers SHOULD be pairwise pseudonymous per Object (a distinct DID per relationship) so Objects cannot trivially correlate a Subject across systems.
- Linking identifiers is itself an *action* that must be authorised by the Subject, or by an Authority with the explicit power and scope, and is logged (Invariant 4).

---

## 9. Service interface

Transport-agnostic. Each operation is a pure function of its request plus a Snapshot. JSON over HTTPS is the reference binding.

| Operation | Request | Response |
|---|---|---|
| `validateAuthority` | `authority_id`, `snapshot` | `{ valid: bool\|Unknown, chain[], findings[] }` |
| `checkRule` | `rule_id`, `snapshot` | `{ competent: bool\|Unknown, exclusions[] }` |
| `contains` | `region_a`, `region_b` | `true \| false \| Unknown` |
| `intersect` | `region_a`, `region_b` | `Region` |
| `projectionsOf` | `action` | candidate `projections[]` + producing evidence (AI output is Evidence) |
| `resolve` | `action`, `as_of`, `snapshot`, `policy` | resolution report `{ result, sigma }` |
| `fileChallenge` | `Challenge` | challenge id; affected Decision becomes `challenged` |
| `getTrace` | `sigma_id` | Σ (with the caller's disclosure level) |
| `proveStatement` | `P1..P7` + parameters | proof object |
| `verifyProof` | proof object | `{ valid: bool, statement }` |

**Example: `resolve`**

```json
// request
{
  "action": "act:2026-0001",
  "as_of": "2026-10-14T00:00:00Z",
  "snapshot": "snap:7f3a…",
  "policy": "policy:forum-a-v1"
}

// response
{
  "result": "Open",
  "reason": "no_admissible_basis",
  "projection": 1,
  "route": null,
  "sigma": "sigma:c91e…",
  "snapshot": "sha256:7f3a…"
}
```

**Errors.** `422` unsupported taxonomy mapping; `409` snapshot hash mismatch; `400` malformed region. **No error code may express "authority granted"; granting always requires a positive proof.**

---

## 10. JSON Schema (draft 2020-12)

The complete, authoritative schema is [`schemas/jurisdiction3d.schema.json`](schemas/jurisdiction3d.schema.json). It defines each published record type in §2–§7, including taxonomy and subject-class lattice records, Subject, Object, Action, Authority, Rule, Relationship, Evidence, Decision, Challenge, Snapshot, ForumPolicy, the trace record (Σ), and ResolutionReport.

The schema uses the shared terms **Subject**, **Object**, **Relationship**, **Authority**, **Rule**, **Region**, **Action**, and **Decision** as defined in this specification and [DIA architecture](DIA.md). L0 is the Subject reference point; D0 is fundamental-rights domain taxonomy. Neither is an additional authority source layer.

## 11. Conformance suite

Machine-readable fixtures are in [`test-vectors/conformance.json`](test-vectors/conformance.json), described by [`test-vectors/conformance.schema.json`](test-vectors/conformance.schema.json). Each vector names a primitive operation, provides its input, and states the expected result or invariant. The JSON fixtures are the canonical test data; the table below is a human-readable index. Fixture inputs are concise harness cases and are not themselves published protocol records; record-shaped inputs MUST conform to the record schema in §10.

An implementation is conformant if it produces the stated outcome for every vector and satisfies §6.6.

### 11.1 Region and chain tests

| ID | Setup | Expected |
|---|---|---|
| TV-01 | `D2.finance.crypto ⊑ D2.finance` | `true` |
| TV-02 | `D2.finance ⊆ D2.finance.crypto` | `false` (closure only downward) |
| TV-03 | `D2.finance ⊆ D2.property` | `false` (siblings) |
| TV-04 | `D2.x ⊆ D0` | `false` (roots not nested) |
| TV-05 | Region `A ∩ B` where `D(A) = D2.finance`, `D(B) = D2.property` | `D = []` → empty, no collision possible |
| TV-06 | Child Authority with `R(child) ⊄ R(parent)` | `Valid = False` (escalation) |
| TV-07 | Child Authority with `P(child) ⊄ P(parent)` | `Valid = False` |
| TV-08 | Child Authority with `V(child) ⊄ V(parent)` | `Valid = False` |
| TV-09 | Parent chain contains a cycle | `Valid = False`, logged |
| TV-10 | Root Authority with `D0.privacy` in D and `d0_grant = null` | `Valid = False` **[SD-1]** |
| TV-11 | Opaque S in a delegated Authority | `Unknown` → `Valid = False`, logged (fail-closed) |
| TV-12 | Delegation evidence only `public_party_statement` | `Valid = False` |
| TV-13 | Region intersection with simultaneous `territory` and `effects` factors | Intersection retains both conditions using `all_of` |
| TV-14 | `(territory OR effects) ∩ (residence OR establishment)` | `(territory OR effects) AND (residence OR establishment)` |
| TV-15 | Context holds `territory` and `residence` for TV-14 | Member of intersection |
| TV-16 | Context holds only `territory` for TV-14 | Not a member of intersection |
| TV-17 | `establishment ⇒ (establishment OR effects)` | `S_inner ⊆ S_outer` |
| TV-18 | `territory AND effects` versus `territory` | First is contained in second; reverse is false |
| TV-19 | Context has simultaneous independent factors | Every listed factor predicate evaluates true; no exclusivity is inferred |

### 11.2 Cascade tests

| ID | Setup | Expected |
|---|---|---|
| TV-20 | Rule with `R_r ⊄ R(issuer)` | Excluded at step 0 (ultra vires), logged |
| TV-21 | Mandatory L1 `F` vs voluntary L2 `P` | L1 prevails at step 2 |
| TV-22 | L1 (UA) `P` vs L1 (X) `F`, no ≻_rec, π(UA) > π(X) | UA rule prevails at step 4 |
| TV-23 | Same as TV-22 but π equal; equal D and S; different issuers | Falls through steps 5–7; if none decide → `Open` (step 8) |
| TV-24 | Same issuer, same region, v1 vs v2, both valid at t | v2 prevails (step 6); no retroactivity before v2 `from` |
| TV-25 | `precedence_rec` contains A ≻ B and B ≻ A | `Open(reason = cyclic_precedence)` |
| TV-26 | Rule violating Φ0 | Excluded at step 1 |
| TV-27 | Two projections, results compatible | `Resolved` |
| TV-28 | Two projections, one `Open` | `Open`, projection named |
| TV-29 | Relationship `disputed`, outcome depends on its existence, no sufficient evidence | `Open`, not assumption |
| TV-30 | Same inputs twice | Byte-identical Σ |
| TV-31 | Induced preference relation contains a cycle (§13.2, OI-6) | `Open(reason = preference_cycle)`, cycle members as candidates |
| TV-32 | Acyclic preference relation | `Resolved`, undefeated rules apply |
| TV-33 | Rule condition uses `condition.expr` (§13.2, SD-3 stage 1) | `Open(reason = unsupported_condition_language)` |
| TV-34 | Empty projection, no claimed authority (§13.2, SD-4 amendment) | `Resolved(∅)` with Σ flag `unattributed_action` |
| TV-35 | Resolution requested with unattested projections (§13.2, SD-2) | `Open(reason = missing_attestation)` |
| TV-36 | Complete attestation record present | Resolution runs |
| TV-37 | Unusable Φ0 record (§13.2, OI-8) | `Open(reason = phi0_unavailable)` |
| TV-38 | Usable Φ0 record, violating rule | Violator excluded at step 1 |
| TV-39 | Unsigned ForumPolicy (§13.2, OI-3) | `Open(reason = policy_unavailable)` |
| TV-41 | Signed policy record without approval (§13.6.3) | `Open(reason = policy_unapproved)` |
| TV-42 | Approved policy outside its validity window (§13.6.3) | `Open(reason = policy_not_in_force)` |

### 11.3 TV-40 — The reference scenario

See machine-readable vector `TV-40` for the abstracted disputed communications restriction scenario, input records, and expected `Open` outcome. It is a protocol behavior fixture, not a finding of fact.

## 12. Spec decisions and open items

Adoption analysis and proposed wording for every SD-n and for the P0/P1 open
issues below are collected in §13; the status columns here track where each
item stands between "proposed" and "adopted".

### 12.1 Proposed decisions requiring normative approval

| ID | Proposal | Blocking impact | Status |
|---|---|---|---|
| SD-1 | Root Authorities with D0 competence require `d0_grant` | P0: authority validation semantics | **Adopted** 2026-12-14 (§13.2) — implemented in `reference/`; the D0Grant record and issuance procedure published (§5.2.1, TV-50, TV-51) |
| SD-2 | Action projections are classifier output recorded as Evidence and attested by a human/Authority | P0: action applicability and accountability | **Adopted** 2026-12-14 as amended (§13.2) — implemented (TV-35, TV-36) |
| SD-3 | Rule conditions use a sandboxed deterministic expression language | P0: deterministic resolution | **Adopted** 2026-12-14 in two stages (§13.2) — stage 1 implemented (TV-33); stage 2 language unselected |
| SD-4 | No admissible basis after step-0 exclusions yields `Open(no_admissible_basis)` for claimed-authority actions | P0: resolver result semantics | **Adopted** 2026-12-14 as amended (§13.2) — implemented (TV-34, TV-40) |
| SD-5 | `Unknown` containment is treated as not contained | P0: fail-closed delegation semantics | **Adopted** 2026-12-14 (§13.2) — implemented in `reference/` |

### 12.2 Open issues ranked by blocking impact

P0 blocks a coherent normative resolver or its conformance result. P1 blocks freezing the core model or an interoperable production profile. P2 can be deferred without changing the current core data model, provided the limitation is explicit.

| Priority | ID | Open issue | Why it blocks | Required resolution | Status |
|---|---|---|---|---|---|
| P0 | OI-6 | Pairwise cascade transitivity and order dependence | Canonical pair order gives repeatability but can make outcomes depend on identifier order when pairwise preferences cycle | Prove confluence, restrict admissible policies, or return `Open` on cycles in the induced rule-preference graph | **Adopted** 2026-12-14 (§13.2) — cycle detection implemented (TV-31, TV-32) |
| P0 | OI-8 | Formal meaning and authority of Φ0 | Step 1 can exclude rules based on an undefined protected-core predicate | Define a typed Φ0 interface, evidence requirements, and fail-closed behavior; retain policy ownership outside the protocol | **Adopted** 2026-12-14 (§13.2) — `Phi0Record` implemented (TV-37, TV-38) |
| P0 | OI-3 | Governance and publication of precedence, proximity weights, and Φ0 | Resolver output depends on these policy inputs | Specify signed/versioned policy format, authorship, approval, change history, and policy validity rules | **Adopted** 2026-12-14 (§13.2, §13.6) — governance process implemented (TV-39, TV-41, TV-42) |
| P1 | OI-1 | Whether applicability `S` and scale `Sc` are orthogonal | A negative result may force a core Region migration | Complete corpus study and publish decision before schema 1.0 freeze; preserve distinct axes until evidence supports a change | **Closed** 2026-12-14 (§13.5) — corpus T-6 ORTHOGONAL; both axes frozen |
| P1 | OI-2 | Domain taxonomy stewardship and cross-version mapping | Implementations need interoperable domain identifiers and mappings | Name a governance process, publication format, compatibility policy, and mapping authority | **Adopted and implemented** 2026-12-14 (§13.5) — `TaxonomyMapping` record, fail-closed unmapped pairs (TV-43, TV-44) |
| P1 | OI-4 | Recognition procedure for an Authority | `status` is recorded, but forum-specific acceptance can affect admissibility and flags | Define forum policy inputs and evidence/appeal procedure; do not hard-code a universal recognition decision | **Adopted and implemented** 2026-12-14 (§13.5) — `recognition_rules` in ForumPolicy (TV-45, TV-46, TV-47) |
| P1 | OI-5 | Whether L3 is a normative layer or a Relationship type | Affects `layer`, consent requirements, and precedence behavior | Choose one canonical model and document mapping for existing records before v1.0 | **Adopted and implemented** 2026-12-14 (§13.5) — λ ∈ {1, 2, 4, 5}; L3 → `kind: "religious_ethical"` (TV-48, TV-49) |
| P2 | OI-7 | Time as a fourth competence axis for retrospective cases | Current validity intervals handle time, but not time-indexed Region geometry | Keep `V` intervals for this version; collect retrospective cases and revisit for a later version | Open |

### 12.3 Implementation tasks

| ID | Task | Status |
|---|---|---|
| T-1 | Complete standalone JSON Schemas for all record types | Complete in `schemas/jurisdiction3d.schema.json` |
| T-2 | Machine-readable fixtures for TV-01…TV-51 | Complete in `test-vectors/conformance.json` |
| T-3 | Reference implementation of §3 and §5 (containment, `Valid`, `Competent`) | Complete in `reference/` |
| T-4 | Reference implementation of §6 with Σ output and snapshot hashing | Complete in `reference/` (§7 envelope with content hash; anchoring out of scope) |
| T-5 | Define at least one concrete proof suite for P1–P3 | Open |
| T-6 | Corpus test for OI-1 (`S`/`Sc` orthogonality) | Complete: corpus in `test-vectors/corpus-t6.json`, checker `reference/corpus_t6.py` (verdict ORTHOGONAL, §13.5) |

---

## 13. Governance notes — adoption analysis for SD-n and OI-n

> **Status.** Analysis for adoption, based on this draft. This section records
> the reasoning; the maintainers **adopted every decision in §13.1–13.2 and the
> P1 directions in §13.5 on 2026-12-14**. The wording in each *Adopted wording*
> block is therefore normative for this draft; the `reference/` implementation
> and the conformance vectors carry it. A future change to an adopted decision
> follows the §13.6 change procedure.

The reference implementation in [`reference/`](reference/README.md) already
makes a harness choice for every item below, marked `HARNESS:` in the code.
Adopting a decision here makes the harness choice normative; rejecting one
requires a matching change to the implementation and its vectors.

### 13.1 Summary and recommended adoption order

| ID | Subject | Blocking impact | Adopted outcome |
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

### 13.2 Spec decisions

#### SD-5 — `Unknown` is treated as not contained

**Status in the draft.** §3.1.4 defines the fail-closed rule; TV-11 covers it;
`reference/jurisdiction3d/authority.py` implements it and logs every `Unknown`
to Σ.

**Analysis.** This is the machine form of Non-Escalation (invariant 3): when
containment cannot be established, authority is not extended. The only systemic
cost is availability — unmapped taxonomy versions or opaque records produce
`Unknown` at scale and block legitimate action. The mitigations already exist:
`Unknown` MUST be logged as a finding (implemented), and the remedy for the
common cause is cross-version mapping under OI-2.

**Adopted wording.** *Adopted. A containment check that cannot be
completed returns `Unknown`; `Unknown` is treated as not contained by `Valid`,
`Competent`, and `applies`, and MUST be recorded in Σ as a finding.*

#### SD-1 — Root Authorities with D0 competence require a `d0_grant`

**Status in the draft.** §5.2 `root_ok`, marked [SD-1]; TV-10 covers it;
implemented in `authority.py` and `resolver.valid_authority`.

**Analysis.** Without the grant, any root authority whose region touches
`D0.*` acquires fundamental-rights competence silently — a direct violation of
invariant 4. The conformance suite and the reference implementation already
depend on it; withdrawing it would break TV-10. The residual open point is not
whether the grant is required but who may issue one; that belongs to taxonomy
stewardship (OI-2) and does not block this decision.

**Adopted wording.** *Adopted. `root_ok(α)` requires
`D0 ∩ R(α).D = ∅ ∨ α.d0_grant ≠ null`. The issuance procedure for `d0_grant`
is governed by the D0 taxonomy stewardship process (OI-2).*

#### SD-4 — No admissible basis after step-0 exclusions

**Status in the draft.** §6.4; TV-40 depends on it; implemented in
`resolver.resolve` under the `claimed_authority` flag.

**Analysis.** The rule prevents a silent `Resolved(∅)` where authority was
claimed but not supported — "conflict is data" applied to absent authority.
One case is left undefined: an action performed under **no claimed authority at
all**. Today that yields an empty `Resolved`, which is too quiet for the same
reason SD-4 exists.

**Adopted wording.** *Adopted, with the following amendment: if a
projection's applicable set is empty because step-0 exclusions occurred and the
action was performed under a claimed authority, the projection is
`Open(no_admissible_basis)`. If no authority is claimed and no rule applies,
the projection is `Resolved(∅)` but MUST carry a Σ flag
`unattributed_action`. An unattributed action never silently closes an audit.*

#### OI-3 — Governance and publication of policy tables

**Status in the draft.** §6.1 defines the ForumPolicy shape and states that
publishing the tables is how the political act becomes visible. Nothing defines
authorship, approval, or change history.

**Analysis.** Resolver output depends on `precedence_rec`, `proximity_weights`,
and Φ0, so these records need the same integrity regime as rules. The required
machinery already exists in §0.5: immutable monotonically versioned records,
canonical JSON (RFC 8785), SHA-256 content hashes, and the Σ anchoring hook
(§7.2). No new concepts are needed.

**Adopted wording.** *Adopted. ForumPolicy, `precedence_rec`,
`proximity_weights`, and Φ0 records are published under the §0.5 record rules:
monotonically versioned, immutable, canonically hashed, and signed by their
forum. A resolver MUST record the policy id and version in every Σ. Publication
MAY be anchored in an append-only log per §7.2. A policy record that is
unsigned or hash-mismatched is treated as unavailable (fail-closed).* The
concrete governance process — authorship, approval, change history, and
validity — is specified in §13.6.

#### OI-8 — Formal meaning and authority of Φ0

**Status in the draft.** §6.3 step 1 applies Φ0; §12.2 records that its
authority is undefined. The reference implementation uses a boolean flag.

**Analysis.** This is the most sensitive point of the specification: step 1 can
exclude rules by a predicate nobody has defined, i.e. political power without a
procedure. The fix follows the pattern already adopted for D0 (SD-1): the model
*applies* a supplied definition and never defines one.

**Adopted wording.** *Adopted as amended. Φ0 is supplied as a typed,
signed, versioned `Phi0Record { id, version, body_ref, issuing_body, evidence,
validity, review_route }` issued by a recognised body. The resolver applies the
predicate; it never interprets the protected core. If no usable `Phi0Record`
is available, step 1 does not pass silently: the projection returns
`Open(reason = "phi0_unavailable")`. Political ownership of Φ0 remains outside
the protocol.*

#### SD-2 — Projections are classifier Evidence with attestation

**Status in the draft.** §4.3 and §4.7 state that projections are classifier
output recorded as Evidence and attested by a human or Authority. The
attestation record, the eligible attesters, and the behaviour when attestation
is missing are unspecified.

**Analysis.** The principle is sound (AI accountability, invariant 12) and
already implies a practical rule: a classifier version hash must be part of the
Evidence so that a disputed projection can be re-examined. The missing piece is
the fail-closed consequence.

**Adopted wording.** *Adopted as amended. The projection set used in
resolution MUST be attested by an Evidence record that names the classifier
implementation hash, the attesting human or Authority, and the hash of the
projection set. Resolution MUST NOT run on unattested projections: the
decision is `Open(reason = "missing_attestation")` and Σ records a finding.
The forum policy defines who may attest for which action classes.*

#### SD-3 — Sandboxed deterministic expression language for rule conditions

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

**Adopted wording.** *Adopted in two stages. Stage 1 (now): the only
normative condition language is the §3.1.3 factor-condition grammar;
`condition.expr` MUST NOT be relied upon and resolvers that encounter it return
`Open(reason = "unsupported_condition_language")`. Stage 2 (separate decision):
a pinned, restricted CEL profile (fixed language version, no side effects,
termination guaranteed) may be adopted as the expression language. This
unblocks deterministic resolution without binding the specification to a
language before a corpus study exists.*

#### OI-6 — Pairwise cascade transitivity and order dependence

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

**Adopted wording.** *Adopted as amended. Conflict pairs are
processed in canonical order. Additionally, before returning `Resolved`, the
resolver MUST check the preference relation induced over the surviving rules by
cascade steps 2–7. If that relation contains a cycle, the projection result is
`Open(reason = "preference_cycle")` with the cycle members as candidates. A
forum whose policy tables produce recurring `preference_cycle` results is
signalled to repair its tables; the protocol does not repair them.*

### 13.3 Implementation impact

| Decision | Change needed in `reference/` | New vectors |
|---|---|---|
| SD-5 | none (already normative-shaped) | TV-11 exists |
| SD-1 | none | TV-10 exists |
| SD-4 | add the `unattributed_action` flag for the unclaimed case — **landed in `reference/`** | TV-34 |
| OI-3 | validate policy signature/hash presence in the resolver — **landed in `reference/`**; governance process specified in §13.6 | TV-39, TV-41, TV-42 |
| OI-8 | replace the boolean Φ0 flag with `Phi0Record` handling — **landed in `reference/`** | TV-37, TV-38 |
| SD-2 | attestation check before resolution — **landed in `reference/`** | TV-35, TV-36 |
| OI-6 | preference-graph cycle detection after the cascade — **landed in `reference/`** | TV-31, TV-32 |
| SD-3 stage 1 | reject `condition.expr` with `unsupported_condition_language` — **landed in `reference/`** | TV-33 |
| OI-2 | `jurisdiction3d.taxonomy`: cross-version mapping, fail-closed unmapped pairs, additive-compatibility check — **landed in `reference/`** | TV-43, TV-44 |
| OI-4 | `jurisdiction3d.recognition`: forum `recognition_rules`, `status_evidence` requirement, Σ flag — **landed in `reference/`** | TV-45, TV-46, TV-47 |
| OI-5 | λ = {1, 2, 4, 5}; reserved-layer exclusion and the `migrate_layer3` mapping — **landed in `reference/`** | TV-48, TV-49 |
| OI-2d (F-2) | `jurisdiction3d.d0grant`: D0Grant record, steward issuance, fail-closed §5.2.1 checks — **landed in `reference/`** | TV-50, TV-51 |

Each adoption should land in this specification, `schemas/jurisdiction3d.schema.json`,
and the conformance vectors in the same change (§12.3 preamble), with the
`HARNESS:` notes in the reference implementation updated or removed as the
harness choices become normative.

### 13.4 Relationship to the regulatory-markets profile

The RM rules (REGULATORY-MARKETS.md §8, RM-1…RM-5) inherit these decisions:
scheme and license validity fail closed like SD-5, PoI evidence never escalates
into authority like SD-1/SD-4, and market policy tables should adopt the OI-3
publication regime once it is normative. No separate decisions are required for
the profile at this stage.

### 13.5 P1 items — what blocks a schema 1.0 freeze

P0 items (§13.1–13.2) block a coherent normative resolver. The P1 items below
block freezing the core data model for an interoperable production profile
(schema 1.0). When adopted, none of them changed resolver semantics; as
implemented, OI-4 and OI-5 added two admissibility rules (forum recognition
and the reserved λ = 3), both fail-closed and Σ-logged. All of them change the
record shapes that 1.0 freezes, which is why they had to be decided before
that freeze, not after.

*Revised 2026-12-14: OI-1, OI-2, OI-4 and OI-5 are all adopted and
closed/implemented; no P1 item blocks the freeze any more.*

**Frozen.** The freeze checklist below is complete (F-6 approved in the
freeze commit of 2026-12-14); schema 1.0 is frozen as of that commit.

| ID | Issue | Status | Outcome |
|---|---|---|---|
| OI-1 | Whether applicability `S` and scale `Sc` are orthogonal | **Closed** 2026-12-14 (corpus T-6) | Both axes retained; `Region` shape frozen with both; corpus varies `Sc` independently of `D` and `S` |
| OI-2 | Domain taxonomy stewardship and cross-version mapping | **Implemented** (TV-43, TV-44) | Named steward, `TaxonomyMapping` records, additive compatibility, unmapped → `Unknown` |
| OI-4 | Recognition procedure for an Authority | **Implemented** (TV-45, TV-46, TV-47) | Forum-level `recognition_rules`; status never silently excludes; `status_evidence` required |
| OI-5 | Whether L3 is a normative layer or a Relationship type | **Implemented** (TV-48, TV-49) | L3 is a Relationship kind; λ = {1, 2, 4, 5}; published migration mapping |

**Freeze checklist.** Every condition below is met; schema 1.0 froze on
2026-12-14. OI-7 (P2, §12.2) stays deferred by design and is not a condition.

| ID | Condition | Evidence | Status |
|---|---|---|---|
| F-1 | OI-1 closes: the T-6 corpus test publishes a corpus in which rules vary `Sc` independently of `D` and `S` | `test-vectors/corpus-t6.json` (16 real instruments, 3 minimal pairs, coverage 0–3) + `reference/corpus_t6.py` verdict ORTHOGONAL (§13.5) | **Done** 2026-12-14 |
| F-2 | The `d0_grant` issuance procedure deferred to the D0 steward (OI-2d, SD-1) is published: who may issue a grant, the required evidence, and revocation | §5.2.1: D0Grant record, steward issuance, evidence rules, revocation lifecycle; `reference/jurisdiction3d/d0grant.py`; vectors TV-50, TV-51 | **Done** 2026-12-14 |
| F-3 | The λ = 3 migration mapping is published (OI-5) | §4.6 kinds + `migrate_layer3` (§13.5, TV-49) | **Done** |
| F-4 | Schemas cover every frozen record type and the conformance fixtures pin their behaviour | T-1, T-2 → Complete; TV-01…TV-51 plus the RM suite run 51/51 and 18/18 | **Done** |
| F-5 | Reference implementation matches the frozen schema (record shapes, reserved values, fail-closed reasons) | T-3, T-4 → Complete; unit suite green | **Done** — re-run at the freeze commit |
| F-6 | The freeze is approved: the schema document is stamped 1.0, this spec's Status line leaves *draft*, and the approval is recorded per the §13.6 change-control practice | this commit (approved by the repository owner, 2026-12-14); schema `specVersion: 1.0`; fixtures `spec_version: 1.0` | **Done** 2026-12-14 |

T-5 (a concrete proof suite for P1–P3) is not a schema-freeze condition — it
proves model properties, not record shapes. With the spec now normative, T-5
remains the main open work item of the 1.x line.

#### OI-1 — Whether applicability `S` and scale `Sc` are orthogonal

**Status in the draft.** §2.2 defines `S` (subject classes plus a factor
condition over the closed set K); §2.3 defines `Sc` as "the highest level at
which a norm claims to act or is enforced", represented as a set of integers.
§3.1.3 intersects them independently. Implementation task T-6 asks for a corpus
test. A negative answer would force a core `Region` migration.

**Analysis.** The two axes answer different questions and neither is derivable
from the other:

* Two rules can share the entire `S` (same subject classes, same connecting
  factors) while claiming different scales — a municipal ordinance and a treaty
  on the same subject matter for the same subjects differ only in `Sc`.
* `Sc` is not derivable from `D` either: `D1.defence` covers both a global
  defence treaty (`Sc = 3`) and a local procurement rule (`Sc = 1`).
* Removing `Sc` would leave scale conflicts invisible to the cascade: the
  specificity step (§6.3 step 5) compares `D` and `S` only, so a local rule
  claiming global effect could win a pair it should not.

The cost of keeping `Sc` is one additive set field whose intersection rule is
plain set inclusion — cheap to carry, cheap to remove later if evidence ever
supports it. The cost of removing it now is a migration of every published
Region record if the corpus later shows independent scale variation.

**Adopted wording.** *Adopted. `S` and `Sc` are orthogonal axes of
𝒥; scale is never derived from `D` or `S`. The `Region` shape is frozen with
both axes for schema 1.0. OI-1 closes when the corpus test (T-6) publishes a
corpus in which rules vary `Sc` independently of `D` and `S`; if no such corpus
exists, the question reopens before the 1.0 freeze.*

**Corpus outcome (T-6, closed 2026-12-14).** The published corpus
[`test-vectors/corpus-t6.json`](../test-vectors/corpus-t6.json) records 16
real, citable instruments projected onto the three axes, with full coverage of
scale levels 0–3. The checker (`reference/corpus_t6.py`, verdict
**ORTHOGONAL**) finds three minimal pairs — norms with identical `D` and
identical `S` but different claimed scale:

* Convention 108+ (`Sc = 2`) vs the German BDSG (`Sc = 1`) — `D0.privacy`,
  natural persons, `territory`;
* MiCA (`Sc = 2`) vs NY BitLicense (`Sc = 1`) — `D2.finance.crypto`, legal
  entities, establishment-or-territory;
* ILO Convention 29 (`Sc = 3`) vs the Seattle Minimum Wage Ordinance
  (`Sc = 1`) — `D2.labour`, natural persons, `territory`.

It also finds same-scale pairs on different domains (e.g. Berne Convention vs
the FATF Recommendations, both `Sc = 3`), so `Sc` determines neither `D` nor
`S`. The corpus varies `Sc` independently of both axes: **OI-1 closes, `Sc` is
retained, and the `Region` shape `D × S × Sc` is frozen for schema 1.0.**

#### OI-2 — Domain taxonomy stewardship and cross-version mapping

**Status in the draft.** §2.1 rule 3 makes a taxonomy a published, versioned
artifact `{ taxonomy_id, version, nodes[], issuer, hash }` and requires an
explicit published mapping for cross-version comparison; without it, the
comparison is `Unknown` (fail-closed, §3.1.4). No steward, mapping format, or
compatibility policy is named.

**Analysis.** Fail-closed semantics make this issue acute: if two forums
publish divergent `D2.finance` subtrees under different taxonomy versions,
every cross-forum containment becomes `Unknown`, and the system blocks —
correctly, but permanently, until someone maps the versions. Without a named
steward and a published mapping format, that "someone" does not exist. The
issue also hosts the `d0_grant` issuance procedure that SD-1 defers to it: the
steward of the `D0` branch is the natural issuer of D0 grants.

**Adopted wording.** *Adopted. (a) Stewardship: a published
governance process names a mapping authority per taxonomy and a compatibility
policy; taxonomy records are signed and hashed under the §0.5 record rules.
(b) Mapping: a versioned `TaxonomyMapping` record
`{ id, version, from: {taxonomy_id, version}, to: {taxonomy_id, version},
pairs: [{a, b, relation: equivalent | narrower | wider | disjoint}] }` governs
cross-version containment; an unmapped pair remains `Unknown`. (c)
Compatibility: within a major version, changes are additive only — new leaves
MUST NOT redefine an existing `⊑` relation between published nodes. A major
version MAY redefine and MUST ship with a mapping. (d) The steward of the
`D0` branch maintains the `d0_grant` issuance procedure required by SD-1.*

**Implementation.** The procedure is published as §5.2.1: the D0Grant record
(steward, basis, evidence, validity, revocation lifecycle) with fail-closed
resolver checks; implemented in `jurisdiction3d.d0grant` (TV-50, TV-51).

**Implementation.** The reference implementation ships
`jurisdiction3d.taxonomy`: `mapped_relation` resolves pairs in either
orientation (`narrower` inverts to `wider`), `region_contains_cross` returns
`True`/`False`/`Unknown` for cross-version D-containment, and
`additive_compatible` detects the prefix-semantics form of a redefinition —
removal of a published ancestor, which implicitly reparents surviving nodes.
`region_contains`, `valid_authority` and `Competent` treat an unmapped
cross-version pair as fail-closed (`Unknown` → not contained; `Competent`
reports `unmapped_taxonomy_versions`). Regions declare their taxonomy as
`"taxonomy": {"id": …, "version": n}`; snapshots carry an optional
`taxonomy_mappings` list of `TaxonomyMapping` records ($def
`taxonomyMapping` in the record schema). Conformance vectors TV-43 (mapped
`equivalent`, cross-version containment holds) and TV-44 (unmapped pair →
`Unknown`, fail-closed) pin the behaviour.

#### OI-4 — Recognition procedure for an Authority

**Status in the draft.** §4.4 records `status ∈ {recognized,
partially_recognized, disputed, effective_control_only}` and states that
"Status and Gap are recorded, not adjudicated". §6.3 note 2 says rules from
authorities with `status ≠ recognized` are not discarded automatically; they
pass with a flag, and recognition is the forum's decision. What a forum does
with that decision is undefined.

**Analysis.** Two failure modes must be avoided at once. Hard-coding a
universal recognition table would violate normative pluralism (invariant 6) —
one forum's "disputed" is another's "recognized". Leaving the semantics empty
makes `status` decorative: the flag would be written and then read by nobody.
The resolution is to give forums a defined place to express their acceptance
rules while the protocol itself records and flags, never decides.

**Adopted wording.** *Adopted. An Authority's `status` claim MUST
reference status evidence (`status_evidence`, §4.7 shape). ForumPolicy gains a
`recognition_rules` parameter: which statuses are admissible for which layers
and powers, the required evidence weights, and the appeal route. Absent
recognition rules, the default is permissive: every status passes the cascade
with a Σ flag. A forum MAY restrict, never upgrade: recognition never extends
an authority's `R_de_jure`, powers, or validity, and `effective_control_only`
alone never satisfies the root evidence requirements of §5.2.*

**Implementation.** The reference implementation ships
`jurisdiction3d.recognition`. `Valid(α)` fails with
`missing_status_evidence` when a non-`recognized` status claim carries no
`status_evidence`. Admissibility consults `policy.recognition_rules`:
statuses listed in the table are admitted for the entry's `layers` and
`powers` (unconstrained when omitted); a status absent from a published
table is excluded with reason `issuer_status_not_recognized`. Either way a
non-`recognized` status always logs the Σ flag
`authority_status:<status>` (`recognition_flag` step) — restricted or not,
the flag is written and visible. `effective_control_only` remains a status,
not an evidence weight: the §5.2 root checks (`source`,
`source_evidence_weight ∈ {cryptographic, institutional}`) are unchanged and
independent. Conformance vectors TV-45 (permissive default → passes with
flag), TV-46 (restrictive table → excluded) and TV-47 (status claim without
evidence → not a valid record) pin the behaviour.

#### OI-5 — Whether L3 is a normative layer or a Relationship type

**Status in the draft.** §1 lists λ3 "Religious/Ethical" as a stack layer;
§4.2 carries `layer` on the Rule; §4.6 carries `kind` on the Relationship. The
cascade uses λ only as "λ ≥ 2" (steps 2 and 7); no vector or rule depends on
λ = 3 specifically. §12.2 requires choosing one canonical model and
documenting the mapping before v1.0.

**Analysis.** Layer λ answers "what kind of source of authority is it" — but
religious and ethical codes typically bind not through an authority holding
competence geometry, but through voluntary membership and consent. Forcing
them into the layer model demands an issuing Authority with `R_de_jure` for
what is in fact a relationship fact. The Relationship model already carries
exactly what L3 needs: `kind`, consent evidence (§6.3 step 0, voluntary rules),
and the collision clause (step 7). Demoting L3 to a Relationship kind loses
nothing the cascade uses, and gains expressibility for norms whose only source
of bindingness is the relationship itself.

**Adopted wording.** *Adopted as amended. L3 is a Relationship
kind (`kind: "religious_ethical"` and siblings), not a normative layer. λ
shrinks to `{1, 2, 4, 5}`; the value 3 is reserved and MUST NOT be assigned to
new rules. Rules of ethical or religious character are issued by authorities
at λ2 or λ5 under a Relationship of the corresponding kind, which carries the
consent evidence and collision clause. Migration: a rule recorded with
`layer: 3` maps to `layer: 2` plus the relationship kind; the mapping MUST be
published before the schema 1.0 freeze. Conformance vectors are unaffected —
none depends on λ = 3.*

**Implementation.** λ is now `{1, 2, 4, 5}` everywhere: §1, §4.2, and the
record schema (`rule.layer`, `object.layer`). A rule recorded with
`layer: 3` is not admissible — the reference resolver excludes it with
reason `reserved_layer_3`. The migration mapping is
`migrate_layer3(rule, kind)`: the rule maps to `layer: 2` (so it is
voluntary, requires `consent_evidence`, and sits under mandatory L1 rules
at cascade step 2) plus a Relationship of the given `kind`
(default `religious_ethical`) listing the rule, which carries the consent
evidence and the collision clause. Conformance vectors TV-48 (layer 3 →
not admissible) and TV-49 (migration mapping) pin the behaviour; the
pre-existing vectors are unaffected, as none used λ = 3.

### 13.6 The OI-3 governance process — publication and change control for policy tables

This subsection specifies the governance process that §13.2 (OI-3) defers to
here. It applies to every policy record a resolver reads: ForumPolicy and its
`precedence_rec` and `proximity_weights` tables, and the `Phi0Record`. The
process reuses mechanisms that already exist in this specification — §0.5
record versioning, §4.7 evidence, §7.2 anchoring — and adds only the roles and
lifecycle they need.

#### 13.6.1 Roles

| Role | Responsibility |
|---|---|
| Policy author | Prepares a change: new tables, new versions, revocations. Any participant MAY author; authorship confers no approval. |
| Governing body | Approves changes. A named, identified Authority (`obj:…`) whose mandate is recorded as Evidence. A forum MUST publish which body governs which policy kind. |
| Publisher | Signs the approved record and anchors its hash (§7.2). MAY be the governing body itself. |

#### 13.6.2 Record shape and lifecycle

An approved policy record carries, in addition to the §0.5 fields:

```json
{
  "id": "policy:…",
  "version": 3,
  "lifecycle": "draft | approved | active | superseded | revoked",
  "approval": { "approved_by": "obj:…", "approval_evidence": ["ev:…"], "time": "…" },
  "validity": { "from": "…", "to": "… | null" },
  "change_log": [ { "version": 3, "summary": "…", "approved_by": "obj:…", "time": "…" } ],
  "content_hash": "sha256:…"
}
```

* **Monotonic versions.** A change creates a new immutable version (§0.5);
  `change_log` MUST contain an entry for every version of the record. An
  approved record without a change-log entry for its own version is unusable.
* **Lifecycle.** `draft` records are never read by a resolver. `active` is the
  only state a resolver treats as available. `superseded` records remain
  addressable so a reviewer can establish which tables applied to a past event;
  `revoked` records are unavailable from the revocation time forward.
* **Validity.** `validity` bounds when a version may resolve; the snapshot's
  `as_of` time MUST fall inside it.

#### 13.6.3 Resolver checks (fail-closed, in order)

1. **Integrity.** The record MUST be signed and its `content_hash` MUST match
   the canonical hash of the record body. Failure → `policy_unavailable`.
2. **Approval.** A non-`draft` record MUST carry an `approval` naming the
   governing body and approval evidence. Failure → `policy_unapproved`.
3. **Validity.** `as_of` MUST be inside `validity`. Failure →
   `policy_not_in_force`.
4. **History.** The `change_log` MUST have an entry for the record's own
   version. Failure → `policy_unavailable`.

Every failure is `Open`, recorded in Σ with a finding; a resolver never falls
back to a default policy table.

#### 13.6.4 Change procedure and contestability

* A change follows **draft → approved → active**: the author publishes the
  draft; the governing body records approval as Evidence; the publisher signs
  and anchors. The previous version becomes `superseded` at the new version's
  `validity.from`.
* **Revocation** follows the same path and MAY be urgent; an urgent revocation
  still produces a signed, anchored record — it cannot be a silent edit.
* Policy decisions are contestable like any other step (§6.6 property 4): a
  Challenge MAY target the approval, the evidence behind it, or the tables
  themselves. The appeal route is the forum's `review_mechanism`, not the
  policy's own `dispute_mechanism`, which the policy under challenge governs.
* `Phi0Record` follows this process identically, with the issuing recognised
  body as governing body (§13.2, OI-8). Political ownership of the protected
  core remains outside the protocol; the protocol governs only the publication
  and change control of the record that carries it.

---

## Appendix A — Worked containment example

```json
{
  "authority": {
    "id": "auth:example-001",
    "R_de_jure": {
      "taxonomy": { "id": "dom-taxonomy", "version": 4 },
      "D": ["D2.finance"],
      "S": { "subject_classes": ["legal_entities"], "factor_condition": { "any_of": ["establishment", "effects"] } },
      "Sc": [0, 1]
    }
  },
  "rule": {
    "id": "rule:example-017",
    "R_r": {
      "taxonomy": { "id": "dom-taxonomy", "version": 4 },
      "D": ["D2.finance.crypto"],
      "S": { "subject_classes": ["legal_entities"], "factor_condition": { "any_of": ["establishment"] } },
      "Sc": [1]
    }
  }
}
```

`Competent(rule:example-017)`:

- D: `D2.finance.crypto ⊑ D2.finance` ✓
- S: classes `legal_entities ⊑ legal_entities` ✓; `establishment ⇒ (establishment OR effects)` ✓
- Sc: `{1} ⊆ {0,1}` ✓
- V: assumed contained ✓

→ `Competent = true`. Had the rule listed `Sc: [2]`, containment would fail and the rule would be excluded at step 0 with `reason = no_competence`.

## Appendix B — Mapping to `regulator.md`

| `regulator.md` concept | Spec element |
|---|---|
| Regulator (authority-bearing Object) | Object + Authority |
| Regulated Subject | Subject linked through a Relationship |
| Authority source | `Authority.source`, `source_evidence` |
| Regulatory domain / geographic / temporal scope | `R_de_jure` (D, S, Sc), `V` |
| Applicable rules | Rules with `issuer = Authority.id` |
| Powers / enforcement | `powers`, `limits` |
| Review / appeal / termination | `review_mechanism`, `revocable`, Challenge |
| Regulator ≠ Jurisdiction | A jurisdiction is a Region/L1 source; a Regulator is an Authority holder inside it |
| Regulator ≠ Sovereign Subject | No Rule targets L0; Authority is bounded by source, scope, purpose |

## License
Apache 2.0
