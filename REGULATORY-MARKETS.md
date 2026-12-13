# DIA Regulatory Markets
### Concept and protocol specification — Draft 0.3.0

[Jurisdiction3D](README.md) | [DIA Stack](DIA.md) | [DIA Regulator](regulator.md) | [Tech Spec](TECH-SPEC.md)

## Status and scope

This document specifies a proposed institutional and technical model for **regulatory markets** compatible with DIA and Jurisdiction3D. It is a design draft, not a statement of existing law, a deployed service, or a claim that the mechanisms below are already implemented by the Jurisdiction3D schema.

It sets out how a public authority could define regulatory outcomes, license private regulators to provide compliance services, require regulated entities to procure those services, and retain public oversight. Jurisdiction3D supplies records and verification primitives for authority, rules, relationships, evidence, decisions, and challenges. It does not create a regulator, grant a license, determine policy outcomes, or replace the competent public authority.

The initial application domain is AI governance. The model is intended to be adaptable to other regulated fields where outcomes can be stated and independently assessed.

## 1. Motivation

AI governance faces two connected constraints:

1. Public institutions may lack the specialist capacity to translate policy into detailed, evolving technical controls.
2. Delegating technical standards to industry alone may leave value choices and accountability outside democratic control.

A regulatory market separates these responsibilities. The public authority specifies the outcomes, licenses and oversees providers, and enforces the public framework. Licensed private regulators develop and deliver methods for assessing and improving compliance. Regulated entities procure an eligible service under the public scheme.

Competition can encourage investment in regulatory methods and technical expertise. It does not by itself guarantee independence, fairness, good outcomes, or democratic legitimacy. Those require public rules, audit, disclosure, contestability, and enforcement.

## 2. Design principles

1. **Public authority sets the mandate.** The public authority decides which entities are covered, the outcomes required, acceptable evidence, licensing criteria, and enforcement consequences.
2. **Private providers implement methods.** A licensed regulator may develop standards, monitoring, testing, and remediation methods within its granted scope.
3. **Licensing is bounded and reviewable.** A license identifies its issuer, legal source, domain, eligible regulated population, powers, limits, validity, and review or appeal route.
4. **Regulated parties cannot buy an exemption.** Procurement selects an eligible service; it does not alter statutory duties, outcomes, or regulator recognition.
5. **Evidence and decisions are distinct.** Tests, model outputs, audits, and regulator findings are evidence. An adverse or legally consequential decision must be issued by an authority empowered under the applicable framework.
6. **Conflicts are surfaced.** Funding by a regulated entity creates an incentive conflict that must be disclosed and controlled; payment alone neither proves nor disproves independence.
7. **Affected parties can challenge.** Regulated entities and affected persons have access to reasoned review, correction, and appeal consistent with governing law.
8. **Interoperability does not harmonize policy by itself.** Jurisdictions may use common evidence formats or recognize each other's assessments while retaining authority over their own outcomes and recognition rules.
9. **Privacy and proportionality apply.** Collection and disclosure of data must be limited to what is needed for the regulatory purpose and lawful in the relevant jurisdiction.
10. **No automatic legitimacy by computation.** A passing score, attestation, cryptographic proof, or protocol resolution cannot alone establish that a policy is legitimate or its outcomes socially acceptable.

## 3. Actors

| Actor | Function | DIA/Jurisdiction3D representation |
|---|---|---|
| Public Scheme Authority (PSA) | Defines the scheme, outcomes, licensing rules, audits, recognition and enforcement | `Object` with `Authority` grounded in legislation or other recognized public source |
| Licensed Private Regulator (LPR) | Provides compliance services within a license and scope | `Object` with a delegated/recognized `Authority`; regulator role is relational |
| Regulated Entity (RE) | Must meet scheme obligations and procure a qualifying service where required | `Object`; its legally relevant conduct is represented through `Action` and relationships |
| Affected Subject | Person or group exposed to impacts of regulated actions | `Subject`, potentially with `affected` standing to challenge |
| Independent Assessor | Audits a regulator, scheme, or outcome evidence | `Object` with bounded authority or contractual role; independence evidence recorded |
| Accreditation/Audit Body | Conducts licensing assessments or ongoing audits for the PSA | `Object` acting under explicitly sourced authority/delegation |
| Appeal or Review Body | Reviews challenges and licensing/enforcement decisions | `Object` and `Authority` under the governing legal framework |
| Technical Service Provider | Supplies tools or tests to an LPR or RE without itself becoming regulator by default | `Object`; service relationship does not imply regulatory authority |

One organization may hold several roles only where the scheme permits it and conflicts are disclosed, assessed, and controlled. An organization is not a regulator merely because it supplies a tool, certifies a product, or publishes a standard.

## 4. Scheme model

A **Regulatory Scheme** is a versioned public framework published by a Public Scheme Authority (PSA). It defines the outcomes and procedures for a regulatory market in a stated jurisdiction and policy domain. A scheme is a policy record; it is not itself a license, a service contract, an assessment, or an enforcement decision.

The scheme has a stable identifier and immutable versions. A change to policy, scope, outcomes, eligibility, or procedures creates a new version with an effective time and transition rules. Earlier versions remain addressable so a reviewer can establish which requirements applied to an event.

A Regulatory Scheme contains at least:

- scheme identifier, issuer, legal basis, jurisdiction(s), and version;
- policy objectives and regulated outcomes;
- scope rules identifying covered actors, systems, actions, and exclusions;
- outcome measures or principles and how evidence is assessed;
- license eligibility, application, renewal, suspension, revocation, and appeal procedures;
- requirements for LPR independence, capability, financial resilience, transparency, and conflicts controls;
- obligations on REs, including procurement, access for monitoring, incident reporting, and cooperation;
- audit and enforcement powers retained by the PSA;
- complaint, challenge, redress, and affected-party participation procedures;
- data governance, confidentiality, retention, and disclosure requirements;
- mutual-recognition rules, if any;
- effective dates, transition rules, and change history.

The scheme may use outcome-based requirements, detailed technical rules, or a combination. The PSA must identify which elements are fixed public requirements and which implementation methods may be chosen by LPRs. Each requirement must have a traceable policy source and a version.

### 4.1.1 Scheme validity conditions

A scheme is eligible for use in a forum only when all of the following are established under that forum's policy:

```text
SchemeUsable(s, t, f) ⇔
    issuer_is_recognized(s.issuer, f)
  ∧ legal_basis_is_evidenced(s.legal_basis, f)
  ∧ scope_is_well_formed(s.scope)
  ∧ outcomes_are_versioned(s.outcomes)
  ∧ procedures_are_defined(s.procedures)
  ∧ t ∈ s.validity
```

This is a profile-level predicate, not a predicate currently implemented by the Jurisdiction3D resolver. A failed or unknown condition must be reported with its reason; implementations must not infer that a scheme is valid merely because it is syntactically well-formed or has a valid hash.

### 4.2 Outcome definition

An outcome is a public requirement against which scheme performance can be assessed. It may be quantitative (for example, a defined ceiling for a measured event rate) or qualitative (for example, a prohibition on unjustified discriminatory impact under an identified legal test).

An outcome record should identify:

- the policy objective and authoritative source;
- the population, actions, and context to which it applies;
- the measurement or reasoned assessment method;
- acceptable uncertainty, sampling, and reporting rules;
- thresholds, where appropriate, and their rationale;
- known limitations and conditions requiring human/legal review;
- version, effective period, and change procedure.

An indicator is not automatically the policy objective. A proxy metric must disclose what it measures, what it omits, and how gaming or distributional effects are assessed.

## 5. Regulatory service and procurement

An LPR service is a versioned offer to perform one or more specified functions, such as conformity assessment, continuous monitoring, incident analysis, testing, remediation oversight, or reporting. The service description must state scope, methods, evidence requirements, limitations, price basis where disclosure is required, subcontractors, conflicts, and complaint route.

Where a scheme requires procurement, the RE must select and maintain a service from the set of LPRs licensed for the relevant scope. The scheme may prescribe how the RE chooses among eligible providers, including portability, continuity, or assignment mechanisms. It must not allow an RE to choose a provider outside the authorized set or to define its own public outcome.

The procurement relationship is distinct from the public authority relationship:

```text
Public Scheme Authority ── licenses/oversees ──> Licensed Private Regulator
Public Scheme Authority ── imposes scheme duty ──> Regulated Entity
Regulated Entity ── procures service from ──> Licensed Private Regulator
Licensed Private Regulator ── assesses/reports ──> Regulated Entity and/or PSA
Affected Subject ── may challenge ──> evidence, authority, rule, or decision
```

The required reporting path and access rights are fixed by the scheme, not solely by the bilateral service contract. A service contract cannot waive mandatory law, prevent public audit, or contract away a lawful challenge.

## 6. Licensing and oversight lifecycle

### 6.1 Application

An applicant submits evidence of legal identity, ownership and control, technical and sector expertise, methods, governance, financial capacity, security, conflicts controls, subcontracting, insurance or equivalent risk arrangements, and complaint handling. The PSA publishes the criteria and application process.

### 6.2 Assessment and grant

The PSA or a properly delegated assessor evaluates each criterion and records supporting evidence, limitations, and reasons. A license must state the LPR's scope, covered scheme and version, powers, conditions, validity, reporting obligations, audit access, and review route. A license grants no authority beyond its explicit terms.

### 6.3 Active supervision

An LPR reports required performance and incidents, preserves auditable records, discloses material changes and conflicts, cooperates with audits, and provides REs and affected parties with the scheme-required explanations. The PSA conducts risk-based and, where warranted, unannounced or independent checks.

### 6.4 Renewal, variation, suspension, and revocation

Changes to a license are prospective, versioned records with reasons and effective times. Suspension or revocation follows published criteria and due process, subject to urgent interim measures where law permits. The PSA provides continuity arrangements for REs if an LPR loses authorization.

### 6.5 Challenge and appeal

The scheme identifies who may challenge, standing, grounds, deadlines, interim effects, decision-maker, and appeal route. A challenge may address the LPR's authority, competence, conflicts, evidence, method, scope, procedure, or a resulting decision. Filing and disposition are recorded; the applicable authority determines legal effect.

## 7. Separation of functions and conflicts

The scheme should distinguish, as appropriate:

- public policy-setting and outcome selection;
- licensing and recognition;
- assessment and service delivery;
- independent audit;
- adjudication of challenges;
- procurement and payment.

Where full separation is impracticable, the scheme documents safeguards, disclosure, recusal, independent checks, and appeal. An LPR must disclose financial, ownership, employment, data, and other relationships that could materially affect its assessment. The PSA defines materiality and remediation requirements.

No LPR may determine its own license status, conclusively adjudicate challenges to its own work without independent review, or change public outcomes through private service terms.

## 8. Regulatory-market rules using UGODAI Proof of Invariant

This section defines a proposed **PoI application profile** for the market rules in this document. UGODAI Proof of Invariant (PoI) is a structural verification protocol for causal-DAG ledgers. It can support verifiable event history, equivocation evidence, deterministic ordering, and conditional finality. It does not independently establish that an LPR is competent, that market participants colluded, or that a regulatory outcome is substantively correct. Those findings require evidence and a competent review authority.

The market ledger records signed proposals and events. A proposal is not effective until it passes the applicable authorization and finality conditions. The scheme declares its validator set, quorum, signing-key ownership, event types, finality conditions, and emergency procedures. PoI validators order and attest ledger events; they do not thereby receive licensing, adjudication, or enforcement authority.

### 8.1 Rule RM-1 — Eligible and contestable selection

1. The PSA publishes the eligible LPR set for each scheme version and scope, with verifiable active license records.
2. The RE selects an LPR only from that set. The selection event identifies the RE, scheme and scope, selected LPR, service version, effective time, and disclosed affiliations or conflicts.
3. The selection is entered in the PoI ledger and becomes effective only after the scheme's declared finality condition. Competing selections for the same RE, scope, and validity interval are resolved by deterministic ledger order; an unresolved conflict is `Open` and cannot silently replace the active selection.
4. An RE may switch providers at renewal or for a published cause, subject to a defined transition period. The PSA may direct temporary assignment when no eligible provider is available. Switching does not erase earlier assessments, challenges, or responsibility.
5. An RE may not select an inactive, suspended, out-of-scope, or unrecognized LPR. Any permitted affiliated-provider selection requires disclosure and independent review.

### 8.2 Rule RM-2 — Payment independence

1. The RE owes the published service fee, but payment must not depend on a favorable finding, certification, risk score, or enforcement outcome.
2. The scheme uses a declared payment arrangement: a fixed published fee, a fee schedule tied to verifiable service units, or a pooled clearing mechanism. Any variable element must be independent of assessment results and disclosed before selection.
3. Payments, refunds, credits, and fee changes are separately recorded as signed events. An undisclosed material payment or outcome-contingent term triggers independent conflict review.
4. An LPR may not withhold or alter findings because of a fee dispute. The scheme defines escrow, collection, or public fallback arrangements for disputed fees.
5. The payer, recipient, beneficial ownership, service period, and fee schedule are available to the PSA and independent auditor. Public disclosure may be aggregated or redacted where law requires, without preventing authorized verification.

### 8.3 Rule RM-3 — Anti-collusion and anti-race-to-the-bottom controls

1. LPRs in a scheme are assessed against the same public outcome definitions and minimum evidence requirements for equivalent scopes. An LPR may innovate on methods but may not lower the public threshold.
2. The PSA compares risk-adjusted performance, audit findings, false-assurance and missed-event rates, complaints, remediation, and conflicts across LPRs. Metrics and limitations are published with context to prevent simple league-table gaming.
3. Signals such as coordinated fee movements, undisclosed shared ownership or clients, implausibly uniform pass rates, selective exclusion of difficult cases, or reciprocal leniency trigger independent investigation. Signals are leads, not proof of collusion.
4. LPRs and validators preserve relevant signed records and cooperate with lawful audits. Deliberate deletion, backdating, unauthorized sequence forks, or concealment of a material conflict is a separate breach.
5. The PSA may use independent sampling, rotating auditors, separation of commercial and assessment staff, concentration limits, and common test suites. No RE may purchase a weaker public standard.
6. PoI equivocation detection may prove that a key signed conflicting events for the same sequence. It preserves both events as evidence. It does not prove cartel conduct, intent, or substantive misconduct; the designated authority determines the consequence.

### 8.4 Rule RM-4 — Quality failure and graduated consequences

1. Before licensing, the PSA defines material failure thresholds, evidence standards, notice, response time, remediation, appeal, and emergency suspension criteria.
2. Where risk permits, poor performance proceeds through proportionate stages: corrective-action order; enhanced monitoring and independent re-audit; restriction of scope or new assignments; suspension; and revocation. Serious or imminent risks may justify an interim restriction under the published procedure.
3. Each stage is a versioned, reasoned decision issued by the competent PSA or review authority. PoI may order and verify the record; it cannot itself decide that quality is inadequate or impose a legal sanction.
4. Decisions identify affected schemes, scopes, clients, pending work, evidence, effective time, review route, and transition direction. Challenges and dissenting attestations remain linked to the record.
5. An LPR may not erase or rewrite prior reports after an adverse finding. Corrections are appended with provenance and links to superseded records.

### 8.5 Rule RM-5 — Continuity after suspension, revocation, or exit

1. Each LPR maintains an approved exit and continuity plan, including records inventory, secure export format, client notice, open-case status, subcontractor dependencies, and tested transfer procedures.
2. The scheme designates a PSA continuity officer and a prequalified backup pool or temporary public service. On suspension, revocation, insolvency, or material outage, the PSA records the event and assigns affected REs to an eligible successor or temporary arrangement.
3. The continuity transition is a new signed event linked to prior coverage and license records. PoI finality preserves the order of status change, notice, transfer, and acceptance; it does not make an unauthorized successor eligible.
4. The outgoing LPR preserves records and securely transfers only information needed for continuity, subject to law, confidentiality, and data minimization. A verifiable snapshot and transfer receipt are recorded; disputes about completeness remain open for review.
5. Pending assessments, incidents, corrective actions, deadlines, and challenges transfer with status and provenance. An incomplete record is not treated as a passed assessment.
6. If no eligible successor is immediately available, the PSA activates the published fallback and informs affected REs of temporary constraints. The gap does not create deemed compliance or authorize an unlicensed provider to act as regulator.

### 8.6 PoI guarantees and limits

PoI can support structural validation of causal-DAG events, detection of equivocation by a signing key, deterministic ordering and execution for the same committed inputs, and conditional finality under declared quorum and checkpoint rules. The scheme must separately address validator independence, quorum capture, key compromise and rotation, data availability, censorship, privacy, and emergency recovery. A finalized record proves what the protocol finalized under its assumptions; it does not prove the truth of an off-ledger claim or the legitimacy of a policy.

### 8.7 Cryptographic mechanisms and what they prove

| Mechanism | Useful evidence | Does not establish by itself |
|---|---|---|
| Digital signatures + PoI equivocation guard | Which key signed which event; conflicting events signed for the same sequence; event provenance | Who controlled a compromised key; why the signer acted; collusion among parties who never equivocated |
| Hash commitments + Merkle inclusion/consistency proofs | That a record was committed by a stated time and that a published log is consistent with prior checkpoints | That the committed record is true or complete at source |
| Threshold signatures / quorum certificates | That the declared threshold of keys approved a state transition | Independence or honesty of the signers; whether a captured quorum made a substantively sound decision |
| Verifiable random functions (VRFs) | Unpredictable, publicly verifiable audit-sample or rotation selection under a committed key and input | That the sample is representative unless the sampling design is sound; that the audited work is good |
| Zero-knowledge proofs / verifiable computation | That a precisely encoded predicate or computation over committed inputs was satisfied, while limiting disclosure | That inputs are truthful, the predicate captures the right policy goal, or the metric is normatively adequate |
| Secure multiparty computation (MPC) | Aggregate fee, performance, or concentration statistics across parties without exposing all raw data, under stated adversary assumptions | Truthfulness of submitted data; collusion beyond the protocol's corruption threshold; legal intent |

Potential collusion indicators—such as synchronized fee changes, anomalous pass-rate convergence, related ownership, or repeated reciprocal decisions—come from statistical and network analysis of signed and independently sourced data. They are **investigation triggers**, not cryptographic proof of an agreement. Determining regulatory quality likewise requires predeclared outcome criteria, representative and independent testing, uncertainty reporting, case-mix adjustment, incident and complaint review, and a reasoned decision by the competent authority. Cryptographic proofs can make the inputs, method version, and calculation auditable; they cannot choose the right criteria or certify the underlying data's truth.

## 9. AI-specific service expectations

For AI-related schemes, the PSA chooses the legally relevant outcomes. Depending on the scheme, an LPR may assess or monitor:

- system purpose, deployment context, and role allocation;
- data and model provenance where relevant and lawfully accessible;
- performance, robustness, security, and changes over time;
- impacts across affected populations and foreseeable uses;
- human oversight and escalation processes;
- incidents, complaints, and corrective actions;
- the adequacy of evaluations and limitations of claimed evidence.

The list is illustrative, not a universal standard. The LPR must state when a test is not valid for a use context or population. AI tools used by an LPR may assist analysis, but their outputs remain evidence or computation records; a legally consequential decision must be attributable to an authorized decision-maker and remain reviewable.

## 10. Cross-jurisdiction operation

An LPR may operate in more than one jurisdiction only where each relevant forum recognizes its authority for the stated scope. A license issued by one PSA does not automatically create authority elsewhere.

Jurisdictions may:

- license independently while accepting common technical evidence formats;
- recognize another jurisdiction's assessments under a published mutual-recognition rule;
- require additional local evidence or review;
- decline recognition where local outcomes or legal protections differ.

Recognition records identify the recognizing authority, source, scope, conditions, validity, and route for withdrawal or challenge. Recognition of an assessment is not necessarily recognition of every rule or decision made by the originating LPR.

## 11. Mapping to Jurisdiction3D

This section is a conceptual mapping. It does not extend the current schema automatically.

| Regulatory-market concept | Jurisdiction3D element or proposed extension |
|---|---|
| PSA | `Object` + `Authority`, with public legal source and scheme scope |
| LPR | `Object` + scoped `Authority` recognized/delegated by PSA; regulator remains a role |
| Regulatory Scheme | Proposed versioned `ForumPolicy` or dedicated `RegulatoryScheme` record |
| Outcome | Proposed typed outcome record linked to source `Rule`/policy and measurement method |
| LPR license | `Authority`/delegation plus license conditions, status and audit requirements |
| RE coverage | `Relationship` with scope, applicable rules, validity, and role |
| Service procurement | Contractual `Relationship`, separate from public authorization and coverage |
| Assessment / monitoring result | `Evidence` and trace (`Σ`); AI-generated analysis is evidence, not decision |
| Public enforcement or binding status | `Decision` issued by an authorized `Authority` under a procedure |
| Audit and review | Evidence, `Challenge`, review mechanism, and versioned decisions |
| Mutual recognition | Recognition `Authority` and evidence scoped to a receiving forum |
| Market integrity data | Proposed reporting records for concentration, conflicts, continuity, outcomes, and complaints |
| PoI ordering and equivocation evidence | Signed causal-DAG deltas, deterministic ordering, equivocation evidence, conditional finality; profile extension, not current Jurisdiction3D schema |

The current technical draft already provides useful foundations: authority source, scope, validity, powers, limits, review mechanism, immutable versioning, evidence, decisions, and challenge. It does not yet define a regulatory-market scheme, a license application lifecycle, outcome metrics, provider selection, market-integrity controls, or mutual-recognition protocol. Those need separate design and, if adopted, schema and conformance work.

## 12. Minimum records for an interoperable implementation

An implementation should be able to publish or reference at least:

1. **Scheme record:** issuer, legal basis, version, scope, outcomes, procedures, and dates.
2. **Outcome record:** policy source, applicability, measurement method, uncertainty, threshold or qualitative test, and version.
3. **License record:** LPR identity, licensing authority, scope, powers, conditions, status, validity, audits, and appeal route.
4. **Service record:** functions, methods, boundaries, limitations, subcontractors, conflicts disclosures, and version.
5. **Coverage record:** RE, selected LPR, covered systems/actions, scheme version, service contract reference, and validity.
6. **Assessment record:** evidence references, sampling and method, findings, uncertainty, affected scope, reviewer, and time.
7. **Oversight record:** audit findings, corrective actions, sanctions or status changes, reasons, and review state.
8. **Challenge record:** filer, standing, target, grounds, procedure, status, and outcome.
9. **Recognition record:** receiving jurisdiction, recognized scope and evidence, conditions, validity, and withdrawal process.

Public disclosure and confidential evidence are separate concerns. An implementation should support selective disclosure while allowing the competent authority or reviewer to obtain information required by law.

## 13. Safeguards against market failure

The public scheme should assess and mitigate at least:

- **Regulatory capture:** disclose dependence, ownership, lobbying, revolving-door, and client concentration risks; preserve public audit and enforcement.
- **Race to the bottom:** use common outcome criteria, comparable reporting, independent sampling, and license consequences for poor performance.
- **Conflicts of interest:** require disclosure and controls where the RE pays the LPR or where the LPR also sells the system or remediation.
- **Market concentration or exit:** monitor provider concentration, ensure transition plans and portability, and define a fallback if no eligible provider is available.
- **Metric gaming:** inspect proxy validity, distributional effects, sampling design, and changes in the underlying system or population.
- **Information asymmetry:** require methods and limitations disclosure sufficient for scrutiny, while protecting lawful confidential information.
- **Unequal access:** consider effects on smaller REs and affected groups; establish proportionate compliance paths without changing core outcomes silently.
- **Fragmented recognition:** publish compatibility and recognition conditions; do not treat a foreign license as self-executing.
- **Unreviewable automation:** preserve human accountability, explanations, and challenge routes for consequential decisions.

These safeguards are policy requirements for a scheme, not guarantees produced by the protocol.

## 14. Conformance questions

A scheme claiming conformance with this draft should be able to answer and evidence:

1. Is the public issuer and legal basis identifiable?
2. Are outcomes and covered actors/actions defined, versioned, and reviewable?
3. Can each LPR's authority, scope, validity, limits, and status be verified?
4. Is the procurement relationship distinct from public licensing and legal coverage?
5. Are assessment methods, evidence, uncertainty, and material limitations recorded?
6. Can the PSA audit LPR performance and take action under a defined procedure?
7. Are conflicts and funding relationships disclosed and managed?
8. Can affected parties challenge relevant evidence, authority, rules, or decisions?
9. Are cross-border recognition conditions explicit and scoped?
10. Are privacy, retention, and disclosure rules identified?
11. Is continuity addressed if a provider is suspended, revoked, or exits?
12. Are public policy choices distinguishable from private implementation methods?

Failure to provide a record should be reported as a gap or unknown, not silently treated as proof of compliance or non-compliance. The competent forum determines the legal consequence.

## 15. Regulatory-market test vectors

The profile vectors are stored in [`test-vectors/regulatory-markets.json`](test-vectors/regulatory-markets.json), described by [`test-vectors/regulatory-markets.schema.json`](test-vectors/regulatory-markets.schema.json). They use the same `id` / `operation` / `input` / `expected` convention as the Jurisdiction3D conformance vectors, but exercise regulatory-market rules proposed in this document. They remain **design vectors**: inputs are abstract profile records, not published protocol records, and where a behavior depends on forum policy, that policy assumption is included in the vector. A reference harness evaluates them in `reference/jurisdiction3d/markets.py` (`python3 reference/run_conformance.py test-vectors/regulatory-markets.json`).

An implementation claiming this profile should produce the stated result and a traceable finding for each vector. An `Open` or `Unknown` result is deliberate where public authorization, scope, evidence, or policy is missing. A passing vector demonstrates only that the specified rule was applied to its input; it does not certify the quality or legitimacy of a scheme.

The vectors cover:

- public provenance and versioning of a scheme;
- LPR licensing, temporal validity, and scope containment;
- procurement from an ineligible provider;
- separation of assessment evidence from binding decisions;
- challenge and independent review;
- jurisdiction-specific mutual recognition;
- behavior when required public policy inputs are absent.
- selection, outcome-independent payment, equivocation handling, graduated consequences, and continuity transitions under the PoI application profile.

## 16. Open design decisions

The following require policy and technical decisions before a normative protocol profile can be issued:

- whether procurement is direct choice, assignment, pooled procurement, or a hybrid;
- which authority licenses LPRs and whether assessors may be delegated;
- minimum and performance-based licensing criteria;
- outcome evidence thresholds and treatment of uncertainty;
- whether an LPR may issue binding decisions or only recommendations and findings;
- audit frequency, random inspection, and public reporting requirements;
- funding models and conflict thresholds;
- procedures for small entities and absence of an eligible provider;
- data access, confidentiality, retention, and affected-person participation;
- mutual-recognition and cross-border liability rules;
- record formats, signatures, status transitions, and conformance vectors.

Until resolved, implementations must not infer a universal answer from this draft.

## 17. Relationship to existing DIA documents

- [README.md](README.md) supplies the manifesto principles and normative vocabulary.
- [DIA.md](DIA.md) describes the broader architecture and institutional principles.
- [regulator.md](regulator.md) defines the regulator as an authority-bearing Object with explicit scope and source.
- [TECH-SPEC.md](TECH-SPEC.md) defines the current machine-readable draft and algorithms.
- [UGODAI Proof of Invariant](https://github.com/ugodai/invariant) describes the causal-DAG verification protocol referenced by the proposed market profile.

This document adds an application model for a market of licensed private regulators. It does not amend the normative meaning of existing fields. Any future schema change should be made in `TECH-SPEC.md`, the JSON Schema, and conformance vectors together.

## Reference

Gillian K. Hadfield & Jack Clark, “Regulatory Markets: The Future of AI Governance,” 65 *Jurimetrics Journal* 195–240 (Winter 2026). The supplied reference text describes government-defined outcomes, government licensing and auditing of private regulators, mandatory procurement by regulated entities, competition in regulatory methods, mutual recognition, and limitations of the model. This draft adapts that institutional proposal to DIA; it is not a substitute for the article or jurisdiction-specific legal analysis.
