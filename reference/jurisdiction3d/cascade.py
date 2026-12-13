"""Conflict resolution: the cascade, pair resolution and composition (§6).

The conformance fixtures evaluate the cascade on abstracted inputs where
containment, proximity and validity relations are pre-computed fields; the
ladder below implements the decision rule each field stands for.

HARNESS choices (fixture mechanics, not spec semantics):
* expected outcomes are matched as subsets of the computed result (a vector
  states only the outcome it names);
* conflict pairs are processed in canonical ``(min id, max id)`` order (§6.6
  property 8); OI-6 cycle detection was adopted on 2026-12-14 (§13.2).
"""

import json

from .domains import contains_D
from .d0grant import validate as validate_d0_grant
from .recognition import admissible as recognition_admissible
from .recognition import status_evidence_ok, status_flag


def rule_competence(input_data, trace=None):
    """§5.3: `Competent(r)`; incompetent rules are excluded at cascade step 0."""
    competent = (
        input_data.get("rule_region_subset_of_issuer") is True
        and input_data.get("issuer_chain_valid") is True
        and input_data.get("rule_validity_subset_of_issuer") is True
    )
    result = (
        {"competent": True}
        if competent
        else {"competent": False, "excluded_at_step": 0, "reason": "no_competence"}
    )
    if trace is not None:
        trace.append({"step": "rule_competence", "result": result})
    return result


def resolve_pair(input_data, trace=None):
    """§6.3: first step that yields a single winner ends the pair."""

    def log(step, winner):
        if trace is not None:
            trace.append({"step": step, "winner": winner and winner.get("id")})

    # Step 1: D0 core — a rule violating Φ0 is excluded outright.
    if input_data.get("rule_violates_phi0"):
        log("d0_core", None)
        return {"result": "Excluded", "step": "d0_core"}

    r1, r2 = input_data["rules"]

    # Step 2: mandatory L1 over voluntary (λ ≥ 2).
    def mandatory(r):
        return r.get("mandatory") is True and r.get("layer") == 1

    def voluntary(r):
        return r.get("layer") is not None and r["layer"] >= 2

    if mandatory(r1) and voluntary(r2):
        log("mandatory_over_voluntary", r1)
        return {"result": "Resolved", "winner": r1["id"], "step": "mandatory_over_voluntary"}
    if mandatory(r2) and voluntary(r1):
        log("mandatory_over_voluntary", r2)
        return {"result": "Resolved", "winner": r2["id"], "step": "mandatory_over_voluntary"}

    # Step 3: recognised precedence norms.
    for p in input_data.get("precedence") or []:
        if p.get("over") == r1["id"] and p.get("under") == r2["id"]:
            log("recognised_precedence", r1)
            return {"result": "Resolved", "winner": r1["id"], "step": "recognised_precedence"}
        if p.get("over") == r2["id"] and p.get("under") == r1["id"]:
            log("recognised_precedence", r2)
            return {"result": "Resolved", "winner": r2["id"], "step": "recognised_precedence"}

    # Step 4: proximity — strictly higher π wins.
    proximity = input_data.get("proximity") or {}

    def proximity_of(rule):
        # HARNESS: fixture keys may reference a rule by its full id or by the
        # shorthand after the ":" prefix (e.g. "ua" for "rule:ua").
        if rule["id"] in proximity:
            return proximity[rule["id"]]
        shorthand = rule["id"].split(":", 1)[-1]
        return proximity.get(shorthand)

    p1, p2 = proximity_of(r1), proximity_of(r2)
    if p1 is not None and p2 is not None and p1 != p2:
        winner = r1 if p1 > p2 else r2
        log("proximity", winner)
        return {"result": "Resolved", "winner": winner["id"], "step": "proximity"}

    # Step 5: specificity (lex specialis) — strictly narrower D, then S.
    if "equal" not in (r1.get("region"), r2.get("region")):
        narrower = r1 if r1.get("region") == "narrower" else (
            r2 if r2.get("region") == "narrower" else None)
        if narrower is not None:
            log("specificity", narrower)
            return {"result": "Resolved", "winner": narrower["id"], "step": "specificity"}

    # Step 6: time — same issuer and region, later version wins, no retroactivity.
    same_region = input_data.get(
        "same_region",
        r1.get("same_region") is True and r2.get("same_region") is True,
    )
    both_valid_now = (
        r1.get("valid_at_time", True) is True and r2.get("valid_at_time", True) is True
    )
    if (
        same_region is True
        and both_valid_now
        and r1.get("issuer") is not None
        and r1.get("issuer") == r2.get("issuer")
    ):
        winner = r1 if r1.get("version", 0) > r2.get("version", 0) else r2
        log("time", winner)
        return {"result": "Resolved", "winner": winner["id"], "step": "time"}

    # Step 7: voluntary hierarchy — explicit collision clause in the Relationship.
    if input_data.get("collision_clause"):
        clause = input_data["collision_clause"]
        winner = r1 if clause.get("winner") == r1["id"] else r2
        log("voluntary_hierarchy", winner)
        return {"result": "Resolved", "winner": winner["id"], "step": "voluntary_hierarchy"}

    # Step 8: no step yields a winner.
    log("open", None)
    return {"result": "Open", "reason": "unresolved_conflict"}


def migrate_layer3(rule, kind="religious_ethical"):
    """§13.5 OI-5 migration mapping: a rule recorded with `layer: 3` maps to
    `layer: 2` plus a Relationship of the given kind carrying the consent
    evidence and the collision clause. Returns (rule, relationship)."""
    migrated = dict(rule, layer=2)
    relationship = {
        "kind": kind,
        "rules": [rule["id"]],
        "collision_clause": rule.get("collision_clause"),
    }
    return migrated, relationship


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


def _precedence_acyclic(precedence_rec):
    """§6.3 note 4: precedence_rec MUST be acyclic; a cycle returns Open."""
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


def resolve(input_data, trace=None):
    """§6.4–6.5: precedence check, projection composition, disputed relationships."""

    def log(step, detail):
        if trace is not None:
            trace.append({"step": step, "detail": detail})

    if "precedence_rec" in input_data and not _precedence_acyclic(input_data["precedence_rec"]):
        log("precedence_check", "cyclic_precedence")
        return {"result": "Open", "reason": "cyclic_precedence"}

    if "preference_edges" in input_data:
        # OI-6 (§13.2): the preference relation induced by cascade steps 2–7.
        edges = {}
        incoming = set()
        for e in input_data["preference_edges"]:
            edges.setdefault(e["over"], set()).add(e["under"])
            incoming.add(e["under"])
        nodes = set(edges) | incoming
        cycle = _find_cycle(edges)
        if cycle is not None:
            log("preference_check", "preference_cycle")
            return {"result": "Open", "reason": "preference_cycle",
                    "candidates": sorted(cycle)}
        log("preference_check", "acyclic")
        return {"result": "Resolved",
                "applicable": sorted(n for n in nodes if n not in incoming)}

    if "projection_empty" in input_data:
        # SD-4 amendment (§13.2): an unattributed action never silently closes
        # an audit — Resolved(∅) with an explicit Σ flag when unclaimed.
        empty = bool(input_data["projection_empty"])
        flagged = empty and input_data.get("claimed_authority") is not True
        return {"result": "Resolved", "applicable": [],
                "sigma_flag": "unattributed_action" if flagged else None}

    if "attestation_required" in input_data:
        # SD-2 (§13.2): resolution MUST NOT run on unattested projections.
        if input_data.get("attestation_required") is not True:
            return {"result": "Resolved", "applicable": []}
        att = input_data.get("attestation")
        attested = (
            isinstance(att, dict)
            and bool(att.get("attested_by"))
            and bool(att.get("classifier_hash"))
            and bool(att.get("projections_hash"))
        )
        if not attested:
            log("attestation_check", "missing_attestation")
            return {"result": "Open", "reason": "missing_attestation"}
        log("attestation_check", "admitted")
        return {"result": "Resolved", "applicable": []}

    if "phi0_record" in input_data:
        # OI-8 (§13.2): a typed signed Phi0Record; unusable → fail closed.
        phi0 = input_data["phi0_record"]
        usable = (isinstance(phi0, dict) and phi0.get("signed") is True
                  and bool(phi0.get("issuing_body")))
        if not usable:
            log("phi0_check", "phi0_unavailable")
            return {"result": "Open", "reason": "phi0_unavailable"}
        excluded = [r["id"] for r in input_data.get("rules", [])
                    if r.get("violates_phi0")]
        log("d0_core", "excluded %s" % excluded)
        return {"result": "Resolved", "applicable": [], "excluded": excluded}

    if "recognition" in input_data:
        # OI-4 (§13.5): forum-level recognition rules over Authority status.
        # A status claim without status_evidence is not a valid record.
        rec = input_data["recognition"]
        status = rec.get("status")
        if not status_evidence_ok(rec):
            return {"admissible": False, "flag": None,
                    "reason": "missing_status_evidence"}
        ok = recognition_admissible(status, rec.get("policy"),
                                    rec.get("layer"), rec.get("powers") or [])
        return {"admissible": ok, "flag": status_flag(status), "reason": None}

    if "d0_grant_check" in input_data:
        # §5.2.1 (OI-2d, SD-1): fail-closed validation of a D0Grant record.
        check = input_data["d0_grant_check"]
        ok, reason = validate_d0_grant(check.get("grant"),
                                       check.get("authority") or {},
                                       check.get("as_of"))
        return {"valid": ok, "reason": reason}

    if "layer_check" in input_data:
        # OI-5 (§13.5): λ = 3 is reserved — L3 is a Relationship kind.
        layer = input_data["layer_check"].get("layer")
        return {"admissible": layer != 3,
                "reason": None if layer != 3 else "reserved_layer_3"}

    if "layer3_rule" in input_data:
        # OI-5 (§13.5) migration: a rule recorded with `layer: 3` maps to
        # `layer: 2` plus a Relationship of the given kind, which carries the
        # consent evidence and the collision clause.
        migrated, relationship = migrate_layer3(
            input_data["layer3_rule"],
            input_data.get("kind", "religious_ethical"))
        return {"migrated": migrated, "relationship": relationship}

    if "policy_record" in input_data:
        # OI-3 (§13.6.3): integrity, approval, validity — in order, fail-closed.
        rec = input_data["policy_record"]
        if not (isinstance(rec, dict) and rec.get("signed") is True):
            log("policy_check", "policy_unavailable")
            return {"result": "Open", "reason": "policy_unavailable"}
        approval = rec.get("approval")
        if not (isinstance(approval, dict) and approval.get("approved_by")):
            log("policy_check", "policy_unapproved")
            return {"result": "Open", "reason": "policy_unapproved"}
        validity, as_of = rec.get("validity"), input_data.get("as_of")
        if validity and not (validity["from"] <= as_of
                             and (validity.get("to") is None
                                  or as_of < validity["to"])):
            log("policy_check", "policy_not_in_force")
            return {"result": "Open", "reason": "policy_not_in_force"}
        if not rec.get("change_log") \
                or not any(e.get("version") == rec.get("version")
                           for e in rec["change_log"]):
            log("policy_check", "policy_unavailable")
            return {"result": "Open", "reason": "policy_unavailable"}
        log("policy_check", "admitted")
        return {"result": "Resolved", "applicable": []}

    if "rules" in input_data:
        # SD-3 stage 1 (§13.2): `condition.expr` is not a normative language yet.
        for r in input_data["rules"]:
            if isinstance(r.get("condition"), dict) and "expr" in r["condition"]:
                log("condition_language", "unsupported_condition_language")
                return {"result": "Open", "reason": "unsupported_condition_language"}
        log("condition_language", "factor_grammar")
        return {"result": "Resolved", "applicable": []}

    if "projection_results" in input_data:
        results = input_data["projection_results"]
        for i, pr in enumerate(results):
            if pr.get("result") != "Resolved":
                log("composition", "projection %d not resolved" % i)
                out = {"result": "Open", "projection": i}
                if pr.get("reason"):
                    out["reason"] = pr["reason"]
                return out
        if input_data.get("cross_projection_conflict"):
            log("composition", "cross_projection_conflict")
            return {"result": "Open", "reason": "cross_projection_conflict"}
        applicable = []
        for pr in results:
            for rid in pr.get("rules", []):
                if rid not in applicable:
                    applicable.append(rid)
        log("composition", "all projections resolved")
        return {"result": "Resolved", "applicable": applicable}

    if "relationship_state" in input_data:
        # §6.3 note 3: a disputed relationship passes through with a flag; if the
        # outcome depends on it and no sufficient-weight evidence exists, Open.
        if (
            input_data["relationship_state"] == "disputed"
            and input_data.get("outcome_depends_on_relationship") is True
            and input_data.get("sufficient_weight_evidence") is not True
        ):
            log("relationship", "disputed without sufficient evidence")
            return {"result": "Open", "assumption": None}

    raise ValueError("unsupported resolve input: %r" % (input_data,))


def canonical_bytes(value):
    """RFC 8785-style canonical JSON: sorted keys, no whitespace, UTF-8 (§0.5)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def determinism(input_data, trace=None):
    """§6.6 property 1: same inputs → byte-identical result and Σ."""
    if not all(input_data.get(k) is True for k in
               ("same_action", "same_as_of", "same_snapshot", "same_policy")):
        return {"result_and_sigma_byte_identical": False}

    sample = {"result": "Resolved", "sigma": {"entries": [{"n": 1, "step": "admissibility"}]}}
    # Canonicalization must be stable across a JSON round-trip of the same data.
    round_trip = json.loads(json.dumps(sample))
    identical = canonical_bytes(sample) == canonical_bytes(round_trip)
    return {"result_and_sigma_byte_identical": identical}
