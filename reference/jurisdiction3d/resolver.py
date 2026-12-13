"""Record-level resolver: ``Res(a, t, Snapshot, ForumPolicy)`` (TECH-SPEC §6).

Unlike :mod:`jurisdiction3d.cascade`, which evaluates the conformance
fixtures' abstracted flags, this module implements the §6.5 reference
algorithm over record-shaped inputs:

* **Region** ``{"D": [...], "S": {"subject_classes": [...], "factor_condition": c}, "Sc": [...]}``
* **Rule**: ``id, issuer, version, layer, modality, mandatory, region,
  validity {"from", "to"}, condition (optional factor condition), consent_evidence``
* **Authority**: ``id, parent, region, powers, validity, source,
  source_evidence_weight, delegation_evidence_weight, d0_grant, status``
* **Action**: ``id, act_type, target, time, claimed_authority, projections``
  where each projection is ``{"d", "u" {"subject_classes", "factors_holding"}, "sc"}``
* **ForumPolicy**: ``root_sources, phi0, precedence_rec, proximity_weights,
  max_chain_depth, dispute_mechanism``

Snapshot roots are content-addressed (§6.1): canonical JSON (§0.5) hashed
with SHA-256. The trace Σ follows §7. Behaviours the spec leaves open are
marked ``HARNESS:`` as in :mod:`jurisdiction3d.cascade`.
"""

import hashlib

from . import applicability
from . import d0grant as d0grant_mod
from . import recognition as recognition_mod
from . import taxonomy as taxonomy_mod
from .cascade import canonical_bytes
from .domains import SUFFICIENT_WEIGHTS, contains_D, is_sub

UNKNOWN = applicability.UNKNOWN if hasattr(applicability, "UNKNOWN") else "Unknown"

D0_PREFIX = "D0"
DEFAULT_MAX_CHAIN_DEPTH = 16
#: Evidence weight classes admitted by §5.2.


# ---------------------------------------------------------------------------
# Snapshot hashing (§6.1)
# ---------------------------------------------------------------------------

def snapshot_hash(snapshot):
    """SHA-256 over the canonical JSON of the whole snapshot (§0.5)."""
    return "sha256:" + hashlib.sha256(canonical_bytes(snapshot)).hexdigest()


def record_root(records):
    """Merkle-style root over a record set: hash of the sorted record hashes."""
    leaves = sorted(
        hashlib.sha256(canonical_bytes(r)).hexdigest() for r in records
    )
    return "sha256:" + hashlib.sha256(canonical_bytes(leaves)).hexdigest()


def freeze_snapshot(snapshot):
    """Return a copy of `snapshot` with per-set roots and the overall hash."""
    frozen = dict(snapshot)
    roots = {
        name: record_root(snapshot.get(name, []))
        for name in ("rules", "authorities", "relationships")
    }
    frozen["roots"] = roots
    body = {k: v for k, v in frozen.items() if k != "hash"}
    frozen["hash"] = snapshot_hash(body)
    return frozen


# ---------------------------------------------------------------------------
# Predicates (§3, §5)
# ---------------------------------------------------------------------------

def region_contains(R_outer, R_inner, mappings=None):
    """§3.2 ``region_contains``; ``Unknown`` containment counts as not contained.

    When the two regions declare different taxonomy versions, D-containment
    goes through the TaxonomyMapping record (§2.1, OI-2); an unmapped pair is
    Unknown — fail-closed, not contained.
    """
    outer_ref = taxonomy_mod.taxonomy_ref(R_outer)
    inner_ref = taxonomy_mod.taxonomy_ref(R_inner)
    if outer_ref and inner_ref and outer_ref != inner_ref:
        if taxonomy_mod.region_contains_cross(R_outer, R_inner,
                                              taxonomy_mod.mapping_for(
                                                  mappings, R_outer, R_inner)) \
                is not True:
            return False
    elif not contains_D(R_outer.get("D", []), R_inner.get("D", [])):
        return False
    if applicability.contains(
            R_outer.get("S", {}).get("factor_condition"),
            R_inner.get("S", {}).get("factor_condition")) is not True:
        return False
    return set(R_inner.get("Sc", [])) <= set(R_outer.get("Sc", []))


def cross_version_unmapped(R_outer, R_inner, mappings):
    """True when the regions declare different taxonomy versions but no
    TaxonomyMapping record covers the pair (fail-closed reason §2.1)."""
    outer_ref = taxonomy_mod.taxonomy_ref(R_outer)
    inner_ref = taxonomy_mod.taxonomy_ref(R_inner)
    if not (outer_ref and inner_ref and outer_ref != inner_ref):
        return False
    return taxonomy_mod.mapping_for(mappings, R_outer, R_inner) is None


def in_region(j, R):
    """``j ∈ R``: domain, applicability factors and scale all hold (§3.2)."""
    if not any(is_sub(j["d"], o) for o in R.get("D", [])):
        return False
    s = R.get("S", {})
    if s.get("subject_classes") and not (
            set(s["subject_classes"]) & set(j.get("u", {}).get("subject_classes", []))):
        return False
    cond = s.get("factor_condition")
    if cond is not None and not applicability.matches(cond, j.get("u", {})):
        return False
    return j.get("sc") in set(R.get("Sc", []))


def _interval_contains(interval, t):
    return interval["from"] <= t and (interval.get("to") is None or t < interval["to"])


def _interval_subset(inner, outer):
    if inner["from"] < outer["from"]:
        return False
    if inner.get("to") is None:
        return outer.get("to") is None
    if outer.get("to") is None:
        return True
    return inner["to"] <= outer["to"]


def valid_authority(authority, authorities, policy, seen=None, depth=0,
                    mappings=None, as_of=None):
    """§5.2 ``Valid(α)`` over record-shaped authorities. Returns (bool, reason|None)."""
    max_depth = policy.get("max_chain_depth", DEFAULT_MAX_CHAIN_DEPTH)
    if depth > max_depth:
        return False, "chain_depth_exceeded"
    if seen is None:
        seen = set()
    if authority["id"] in seen:
        return False, "delegation_cycle"
    seen = seen | {authority["id"]}

    # OI-4 (§13.5): a non-recognized status claim MUST reference status evidence.
    if not recognition_mod.status_evidence_ok(authority):
        return False, "missing_status_evidence"

    if authority.get("parent") is None:
        # root_ok (§5.2): recognised source, sufficient evidence, D0 grant [SD-1].
        source = authority.get("source")
        if source not in policy.get("root_sources", []):
            return False, "unrecognized_root_source"
        if authority.get("source_evidence_weight") not in SUFFICIENT_WEIGHTS:
            return False, "insufficient_evidence"
        region_D = authority.get("region", {}).get("D", [])
        needs_grant = any(d == D0_PREFIX or d.startswith(D0_PREFIX + ".") for d in region_D)
        if needs_grant:
            # SD-1 + §5.2.1 (OI-2d): the grant MUST be a valid D0Grant record.
            grant = authority.get("d0_grant")
            if grant is None:
                return False, "missing_d0_grant"
            ok, reason = d0grant_mod.validate(grant, authority, as_of)
            if not ok:
                return False, reason
        return True, None

    parent = next((a for a in authorities if a["id"] == authority.get("parent")), None)
    if parent is None:
        return False, "missing_parent"
    if not region_contains(parent.get("region", {}), authority.get("region", {}),
                           mappings):
        return False, "scope_escalation"
    if not set(authority.get("powers", [])) <= set(parent.get("powers", [])):
        return False, "power_escalation"
    if not _interval_subset(authority.get("validity", parent["validity"]),
                            parent.get("validity")):
        return False, "validity_escalation"
    if authority.get("delegation_evidence_weight") not in SUFFICIENT_WEIGHTS:
        return False, "insufficient_evidence"
    ok, reason = valid_authority(parent, authorities, policy, seen, depth + 1,
                                 mappings, as_of)
    if not ok:
        return False, reason
    return True, None


def competent(rule, snapshot, policy, trace=None):
    """§5.3 ``Competent(r)``: valid issuer chain and rule region within issuer region."""
    mappings = snapshot.get("taxonomy_mappings")
    issuer = next((a for a in snapshot["authorities"]
                   if a["id"] == rule.get("issuer")), None)
    if issuer is None:
        return False, "missing_issuer"
    ok, reason = valid_authority(issuer, snapshot["authorities"], policy,
                                 mappings=mappings, as_of=snapshot.get("as_of"))
    if not ok:
        return False, "issuer_invalid:" + reason
    if cross_version_unmapped(issuer.get("region", {}), rule.get("region", {}),
                              mappings):
        return False, "unmapped_taxonomy_versions"
    if region_contains(issuer.get("region", {}), rule.get("region", {}),
                       mappings) is not True:
        return False, "no_competence"
    return True, None


def applies(rule, j, t):
    """§5.6 ``applies``: the action's projection lies in the rule's region at time t."""
    return in_region(j, rule.get("region", {})) and _interval_contains(rule["validity"], t)


# ---------------------------------------------------------------------------
# The cascade (§6.3)
# ---------------------------------------------------------------------------

def _pair_steps(r1, r2, a, j, snap, policy):
    """Yield ``(step_name, winner|None)`` for the cascade ladder, steps 2–7."""
    def mandatory(r):
        return r.get("mandatory") is True and r.get("layer") == 1

    def voluntary(r):
        return r.get("layer", 1) >= 2

    if mandatory(r1) and voluntary(r2):
        yield "mandatory_over_voluntary", r1
        return
    if mandatory(r2) and voluntary(r1):
        yield "mandatory_over_voluntary", r2
        return

    for p in policy.get("precedence_rec", []):
        if {p["over"], p["under"]} == {r1["id"], r2["id"]}:
            yield "recognised_precedence", r1 if p["over"] == r1["id"] else r2
            return

    weights = policy.get("proximity_weights", {})

    def pi(rule):
        # π(r, a) = Σ_k w_k · [factor k holds for r in a] (§6.3 step 4). A rule
        # invokes its declared connecting factors; undeclared defaults to every
        # factor holding for the projection.
        invoked = rule.get("connecting_factors",
                           j.get("u", {}).get("factors_holding", []))
        holding = set(j.get("u", {}).get("factors_holding", []))
        return sum(w for k, w in weights.items() if k in invoked and k in holding)

    p1, p2 = pi(r1), pi(r2)
    if p1 != p2:
        yield "proximity", r1 if p1 > p2 else r2
        return

    if contains_D(r2["region"]["D"], r1["region"]["D"]) and \
            r1["region"]["D"] != r2["region"]["D"]:
        yield "specificity", r1  # strictly narrower D
        return
    if contains_D(r1["region"]["D"], r2["region"]["D"]) and \
            r1["region"]["D"] != r2["region"]["D"]:
        yield "specificity", r2
        return

    same_region = region_contains(r1["region"], r2["region"]) and \
        region_contains(r2["region"], r1["region"])
    if r1.get("issuer") == r2.get("issuer") and same_region:
        yield "time", r1 if r1.get("version", 0) > r2.get("version", 0) else r2
        return

    clause = None
    for rel in snap.get("relationships") or []:
        if rel.get("collision_clause") and rel.get("collision_clause").get("winner") \
                in (r1["id"], r2["id"]):
            clause = rel["collision_clause"]
            break
    if clause:
        yield "voluntary_hierarchy", r1 if clause["winner"] == r1["id"] else r2
        return

    yield "open", None


def _incompatible(m1, m2):
    return {m1, m2} in ({"O", "F"}, {"P", "F"}, {"O", "O"})


def resolve(action, t, snapshot, policy):
    """§6.5 reference algorithm. Returns the decision record and its trace Σ.

    The returned decision carries ``sigma`` — the full §7 envelope with its
    own content hash — and ``trace``, the entry list for convenience.
    """
    entries = []

    def log(entry):
        entry["n"] = len(entries) + 1
        entries.append(entry)
        return entry

    def finish(result):
        sigma = _sigma_envelope(action, snapshot, policy, entries, result)
        result["sigma"] = sigma
        result["trace"] = entries
        return result, entries

    # OI-3 (§13.6.3): policy integrity, approval, validity, history — in order.
    if policy.get("signed") is not True:
        result = _open_result([], "policy_unavailable", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "policy_check",
             "outcome": "open", "reason": "policy_unavailable"})
        return finish(result)

    approval = policy.get("approval")
    if not (isinstance(approval, dict) and approval.get("approved_by")):
        result = _open_result([], "policy_unapproved", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "policy_check",
             "outcome": "open", "reason": "policy_unapproved"})
        return finish(result)

    validity = policy.get("validity")
    as_of = snapshot.get("as_of")
    if validity and not (validity["from"] <= as_of
                         and (validity.get("to") is None or as_of < validity["to"])):
        result = _open_result([], "policy_not_in_force", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "policy_check",
             "outcome": "open", "reason": "policy_not_in_force"})
        return finish(result)

    if not policy.get("change_log") \
            or not any(e.get("version") == policy.get("version")
                       for e in policy["change_log"]):
        result = _open_result([], "policy_unavailable", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "policy_check",
             "outcome": "open", "reason": "policy_unavailable",
             "detail": "missing_change_log_entry"})
        return finish(result)

    if not _precedence_acyclic(policy.get("precedence_rec", [])):
        result = _open_result([], "cyclic_precedence", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "precedence_check",
             "outcome": "open", "reason": "cyclic_precedence"})
        return finish(result)

    # OI-8 (§13.2): Φ0 is a typed signed Phi0Record; the model applies it and
    # never defines it. Without a usable record, step 1 cannot pass silently.
    phi0 = policy.get("phi0")
    phi0_usable = (
        isinstance(phi0, dict)
        and phi0.get("signed") is True
        and bool(phi0.get("issuing_body"))
    )
    if not phi0_usable:
        result = _open_result([], "phi0_unavailable", None,
                              policy.get("dispute_mechanism"), snapshot)
        log({"projection": None, "step": "phi0_check",
             "outcome": "open", "reason": "phi0_unavailable"})
        return finish(result)

    # SD-2 (§13.2, adopted): resolution MUST NOT run on unattested
    # projections. The forum policy MAY relax this per action class
    # (attestation_required: false).
    if policy.get("attestation_required") is not False:
        att = action.get("attestation")
        attested = (
            isinstance(att, dict)
            and bool(att.get("attested_by"))
            and bool(att.get("classifier_hash"))
            and bool(att.get("projections_hash"))
        )
        if not attested:
            result = _open_result([], "missing_attestation", None,
                                  policy.get("dispute_mechanism"), snapshot)
            log({"projection": None, "step": "attestation_check",
                 "outcome": "open", "reason": "missing_attestation"})
            return finish(result)
        log({"projection": None, "step": "attestation_check",
             "outcome": "admitted", "attested_by": att.get("attested_by")})

    # SD-3 stage 1 (§13.2): `condition.expr` is not a normative language yet.
    for r in snapshot["rules"]:
        if isinstance(r.get("condition"), dict) and "expr" in r["condition"]:
            result = _open_result([r["id"]], "unsupported_condition_language", None,
                                  policy.get("dispute_mechanism"), snapshot)
            log({"projection": None, "step": "condition_language",
                 "inputs": [{"rule": r["id"], "version": r.get("version")}],
                 "outcome": "open", "reason": "unsupported_condition_language"})
            return finish(result)

    results = []
    for i, j in enumerate(action.get("projections", [])):
        admitted, excluded = [], []
        for r in snapshot["rules"]:
            ok, why = _admissible(r, j, t, action, snapshot, policy)
            target = admitted if ok else excluded
            target.append(r if ok else {"rule": r["id"], "reason": why})
            log({"projection": i, "step": "admissibility",
                 "inputs": [{"rule": r["id"], "version": r.get("version")}],
                 "outcome": "admitted" if ok else "excluded", "reason": why})
            # OI-4 (§13.5): a non-recognized issuer status always carries a Σ
            # flag — permissive default passes it, restrictive rules exclude.
            issuer = next((a for a in snapshot["authorities"]
                           if a["id"] == r.get("issuer")), None)
            flag = recognition_mod.status_flag(
                (issuer or {}).get("status"))
            if ok and flag:
                log({"projection": i, "step": "recognition_flag",
                     "inputs": [{"rule": r["id"], "version": r.get("version")}],
                     "outcome": "flagged", "reason": flag})
        if not admitted and excluded:
            # SD-4: a claimed-authority action left with no admissible rule.
            if action.get("claimed_authority"):
                result = _open_result(
                    [e["rule"] for e in excluded], "no_admissible_basis", i,
                    policy.get("dispute_mechanism"), snapshot)
                return finish(result)

        step1 = [r for r in admitted if not r.get("violates_phi0")]
        d0_excluded = [r["id"] for r in admitted if r not in step1]
        if d0_excluded:
            log({"projection": i, "step": "d0_core",
                 "inputs": [{"rule": rid, "version": None} for rid in d0_excluded],
                 "outcome": "excluded", "reason": "violates_phi0"})

        surviving = list(step1)
        pairs = sorted(
            ((min(a_["id"], b_["id"]), max(a_["id"], b_["id"]))
             for x, a_ in enumerate(surviving)
             for b_ in surviving[x + 1:]
             if _incompatible(a_.get("modality"), b_.get("modality"))),
        )

        # OI-6 (§13.2): the pairwise cascade can produce a cyclic preference
        # relation, in which case the winner would depend on identifier order.
        # Compute the induced relation first; a cycle is Open, never a winner.
        pairwise = {}
        for lo, hi in pairs:
            r1 = next(r for r in surviving if r["id"] == lo)
            r2 = next(r for r in surviving if r["id"] == hi)
            winner = None
            deciding_step = None
            for step_name, w in _pair_steps(r1, r2, action, j, snapshot, policy):
                winner = w
                if winner is not None:
                    deciding_step = step_name
                    break
            if winner is None:
                log({"projection": i, "step": "open",
                     "inputs": [{"rule": lo, "version": r1.get("version")},
                                {"rule": hi, "version": r2.get("version")}],
                     "outcome": "open"})
                result = _open_result([lo, hi], "unresolved_conflict", i,
                                      policy.get("dispute_mechanism"), snapshot)
                return finish(result)
            pairwise[(lo, hi)] = (winner["id"], deciding_step)

        edges = {}
        for (lo, hi), (over, _step) in pairwise.items():
            under = hi if over == lo else lo
            edges.setdefault(over, set()).add(under)
        cycle = _find_cycle(edges)
        if cycle is not None:
            result = _open_result(sorted(cycle), "preference_cycle", i,
                                  policy.get("dispute_mechanism"), snapshot)
            log({"projection": i, "step": "preference_check",
                 "outcome": "open", "reason": "preference_cycle",
                 "cycle": sorted(cycle)})
            return finish(result)

        for lo, hi in pairs:
            if lo not in [r["id"] for r in surviving] \
                    or hi not in [r["id"] for r in surviving]:
                continue  # already eliminated by an earlier pair
            r1 = next(r for r in surviving if r["id"] == lo)
            r2 = next(r for r in surviving if r["id"] == hi)
            winner_id, step_name = pairwise[(lo, hi)]
            winner = r1 if r1["id"] == winner_id else r2
            log({"projection": i, "step": step_name,
                 "inputs": [{"rule": lo, "version": r1.get("version")},
                            {"rule": hi, "version": r2.get("version")}],
                 "outcome": "resolved", "winner": winner_id})
            surviving = sorted(
                [r for r in surviving if r["id"] not in (lo, hi)] + [winner],
                key=lambda r: r["id"],
            )

        if not surviving and not action.get("claimed_authority"):
            # SD-4 amendment (§13.2): an unattributed action never silently
            # closes an audit — Resolved(∅) with an explicit Σ flag.
            log({"projection": i, "step": "unattributed_action_flag",
                 "outcome": "flagged", "reason": "unattributed_action"})

        # Spillover flag (§5.4): projection outside the issuer's de jure region.
        for r in surviving:
            issuer = next((a for a in snapshot["authorities"]
                           if a["id"] == r.get("issuer")), None)
            if issuer is not None and not in_region(j, issuer.get("region", {})):
                log({"projection": i, "step": "spillover_flag",
                     "inputs": [{"rule": r["id"], "version": r.get("version")}],
                     "outcome": "flagged", "reason": "spillover"})

        results.append(surviving)

    if not results:
        result = _open_result([], "no_projection", None,
                              policy.get("dispute_mechanism"), snapshot)
        return finish(result)

    applicable = []
    for surviving in results:
        for r in surviving:
            if r["id"] not in [x["id"] for x in applicable]:
                applicable.append(r)
    result = {
        "result": "Resolved",
        "applicable": [r["id"] for r in applicable],
        "snapshot": snapshot.get("hash"),
        "policy": {"id": policy.get("id"), "version": policy.get("version")},
    }
    log({"projection": None, "step": "composition",
         "outcome": "resolved", "applicable": [r["id"] for r in applicable]})
    return finish(result)


def _open_result(candidates, reason, projection, route, snapshot):
    return {
        "result": "Open",
        "candidates": candidates,
        "reason": reason,
        "projection": projection,
        "route": route,
        "snapshot": snapshot.get("hash"),
    }


def _find_cycle(edges):
    """Return the set of nodes on the first found cycle, or None (iterative DFS)."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {}
    stack = []

    for start in sorted(edges):
        if color.get(start, WHITE) != WHITE:
            continue
        stack = [start]
        while stack:
            node = stack[-1]
            if color.get(node, WHITE) == WHITE:
                color[node] = GREY
            advanced = False
            for nxt in sorted(edges.get(node, ())):
                if color.get(nxt, WHITE) == GREY:
                    # Found a grey node on the current path: extract the cycle.
                    idx = stack.index(nxt)
                    return set(stack[idx:])
                if color.get(nxt, WHITE) == WHITE:
                    stack.append(nxt)
                    advanced = True
                    break
            if not advanced:
                color[node] = BLACK
                stack.pop()
    return None


def _sigma_envelope(action, snapshot, policy, entries, result):
    """§7.1: assemble the Σ record and seal it with its content hash."""
    findings = []
    if policy.get("dispute_mechanism") is None:
        findings.append({"type": "missing_review_mechanism"})
    for entry in entries:
        if entry.get("step") == "spillover_flag":
            authority = next((a for a in snapshot["authorities"]
                              if a["id"] == _entry_rule_ids(entry)[0]), None)
            findings.append({"type": "gap", "authority": authority and authority["id"],
                             "region": authority and authority.get("region")})
        if entry.get("step") == "unattributed_action_flag":
            findings.append({"type": "unattributed_action",
                             "projection": entry.get("projection")})
        if entry.get("outcome") == "open" and entry.get("reason") in (
                "missing_attestation", "phi0_unavailable", "policy_unavailable",
                "policy_unapproved", "policy_not_in_force"):
            findings.append({"type": entry["reason"]})
    for r in snapshot["rules"]:
        # HARNESS: a rule without a record hash has no verifiable version history.
        if "record_hash" not in r:
            findings.append({"type": "unverifiable_rule_version", "rule": r["id"]})

    sigma = {
        "sigma_id": None,
        "action": action.get("id"),
        "as_of": snapshot.get("as_of"),
        "snapshot": snapshot.get("hash"),
        "policy": {"id": policy.get("id"), "version": policy.get("version")},
        "entries": entries,
        "findings": findings,
        "result": result.get("result"),
    }
    # Two-step seal: sigma_id derives from the id-less body, then the hash
    # seals the envelope with the sigma_id in place (no circularity).
    id_digest = hashlib.sha256(canonical_bytes(sigma)).hexdigest()
    sigma["sigma_id"] = "sigma:" + id_digest[:16]
    digest = "sha256:" + hashlib.sha256(canonical_bytes(sigma)).hexdigest()
    sigma["hash"] = digest
    return sigma


def _entry_rule_ids(entry):
    return [i["rule"] for i in entry.get("inputs", [])]


def _admissible(r, j, t, action, snapshot, policy):
    """Cascade step 0: competence, chain validity, applicability, consent,
    forum recognition of the issuer's status (§13.5 OI-4)."""
    ok, why = competent(r, snapshot, policy)
    if not ok:
        return False, why
    issuer = next((a for a in snapshot["authorities"]
                   if a["id"] == r.get("issuer")), None)
    if issuer is not None and not recognition_mod.admissible(
            issuer.get("status"), policy.get("recognition_rules"),
            r.get("layer"), issuer.get("powers") or []):
        return False, "issuer_status_not_recognized"
    if r.get("layer") == 3:
        # OI-5 (§13.5): λ = 3 is reserved; L3 is a Relationship kind.
        return False, "reserved_layer_3"
    if not applies(r, j, t):
        return False, "not_applicable"
    cond = r.get("condition")
    if cond is not None and not applicability.matches(cond, j.get("u", {})):
        return False, "condition_not_satisfied"
    if r.get("layer", 1) >= 2 and not r.get("consent_evidence"):
        return False, "missing_consent_evidence"
    return True, None


def _precedence_acyclic(precedence_rec):
    edges = {}
    for p in precedence_rec:
        edges.setdefault(p["over"], set()).add(p["under"])
    WHITE, GREY, BLACK = 0, 1, 2
    color = {}

    def visit(node):
        color[node] = GREY
        for nxt in edges.get(node, ()):
            if color.get(nxt, WHITE) == GREY:
                return False
            if color.get(nxt, WHITE) == WHITE and not visit(nxt):
                return False
        color[node] = BLACK
        return True

    nodes = set(edges)
    for targets in edges.values():
        nodes |= targets
    return all(color.get(n, WHITE) != WHITE or visit(n) for n in sorted(nodes))
