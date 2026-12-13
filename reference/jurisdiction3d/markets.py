"""Regulatory Markets profile evaluators (REGULATORY-MARKETS.md, rules RM-1…RM-5).

Like :mod:`jurisdiction3d.cascade`, these evaluators run on the profile's
abstracted vector inputs: each operation applies the rule stated in the
regulatory-markets draft to its input flags. Inputs are abstract profile
records, not published protocol records (REGULATORY-MARKETS.md §15).

Cross-cutting invariants, common to every operation:

* cryptographic ordering (PoI) verifies records; it never grants licensing,
  adjudication or enforcement authority, so ``collusion_proven`` is always
  ``False`` and sanctions require a competent authority;
* assessments are ``Evidence``; only a decision by an authorized authority
  becomes a binding ``Decision``;
* an absent authorization, scope match or review mechanism yields an
  ``Open`` result, never a default in anyone's favour.
"""


def _usability(scheme, forum_recognizes_issuer, as_of):
    """Scheme validity: recognized issuer, well-formed record, in force."""
    if not forum_recognizes_issuer:
        return {"result": "NotUsable", "reason": "issuer_not_recognized"}
    if not scheme.get("outcomes_versioned"):
        return {"result": "Open", "reason": "outcome_version_missing",
                "assume_valid": False}
    if not scheme.get("legal_basis_evidenced"):
        return {"result": "NotUsable", "reason": "legal_basis_missing"}
    if not scheme.get("scope_well_formed"):
        return {"result": "NotUsable", "reason": "scope_not_well_formed"}
    if not scheme.get("procedures_defined"):
        return {"result": "NotUsable", "reason": "procedures_missing"}
    validity = scheme["validity"]
    if not (validity["from"] <= as_of
            and (validity.get("to") is None or as_of < validity["to"])):
        return {"result": "NotUsable", "reason": "scheme_not_in_force"}
    return {"result": "Usable", "reason": None}


def scheme_validity(inp):
    return _usability(inp["scheme"], inp["forum_recognizes_issuer"], inp["as_of"])


def lpr_authorization(inp):
    scope, license_ = inp["scheme_scope"], inp["license"]
    if not license_.get("issuer_recognized"):
        return {"authorized": False, "reason": "issuer_not_recognized"}
    if not license_.get("active"):
        return {"authorized": False, "reason": "license_not_active"}
    if license_.get("valid_at_time") is not True:
        return {"authorized": False, "reason": "license_not_valid_at_time"}
    within = (
        license_.get("jurisdiction") == scope.get("jurisdiction")
        and set(license_.get("domains", [])) <= set(scope.get("domains", []))
        and set(license_.get("covered_actors", [])) <= set(scope.get("covered_actors", []))
    )
    if not within:
        return {"authorized": False,
                "reason": "license_scope_exceeds_scheme_or_forum_scope"}
    return {"authorized": True, "reason": None}


def procurement_eligibility(inp):
    eligible = (
        (not inp.get("scheme_requires_lpr"))
        or (inp.get("selected_lpr_license_active") is True
            and inp.get("selected_lpr_scope_matches") is True)
    )
    return {
        "procurement_qualifies": eligible,
        "reason": None if eligible else "provider_not_eligible",
        # A procurement that fails provider eligibility does not convert a
        # regulated function into an unregulated one.
        "public_duty_waived": False,
    }


def assessment_vs_decision(inp):
    if inp.get("decision_authority") is None:
        # An AI-generated assessment is recorded as Evidence; without an
        # authorized decision-maker it binds nobody.
        return {"record_type": "Evidence", "binding_decision_issued": False,
                "reason": "issuer_not_authorized_decision_authority"}
    return {"record_type": "Decision", "binding_decision_issued": True, "reason": None}


def challenge_review(inp):
    if inp.get("original_assessor_is_review_body") \
            and not inp.get("independent_review_available"):
        # No LPR may conclusively adjudicate challenges to its own work.
        return {"challenge_recorded": bool(inp.get("challenger_has_standing")),
                "review_result": "Open", "finding": "independent_review_missing"}
    return {"challenge_recorded": bool(inp.get("challenger_has_standing")),
            "review_result": "Reviewed", "finding": None}


def mutual_recognition(inp):
    if not inp.get("origin_license_active"):
        return {"recognized_in_receiving_forum": False,
                "reason": "origin_license_not_active"}
    if not inp.get("receiving_forum_recognizes_origin"):
        return {"recognized_in_receiving_forum": False,
                "reason": "no_receiving_forum_recognition"}
    if not inp.get("receiving_forum_scope_match"):
        return {"recognized_in_receiving_forum": False,
                "reason": "recognition_scope_mismatch"}
    return {"recognized_in_receiving_forum": True, "reason": None}


def lpr_selection(inp):
    eligible = (
        inp.get("selected_lpr") in inp.get("eligible_lprs", [])
        and inp.get("license_active") is True
        and inp.get("scope_matches") is True
    )
    if eligible:
        return {"selection_effective": True, "reason": None,
                "active_selection_unchanged": False}
    # RM-1: an ineligible selection cannot silently replace the active one.
    return {"selection_effective": False, "reason": "provider_not_eligible",
            "active_selection_unchanged": True}


def lpr_payment(inp):
    if inp.get("payment_contingent_on_favorable_finding"):
        # RM-2: payment must not depend on a favorable finding.
        return {"payment_permitted": False, "finding": "outcome_contingent_payment",
                "independent_review_required": True}
    if not inp.get("fee_disclosed_before_selection", True):
        return {"payment_permitted": False, "finding": "undisclosed_fee_term",
                "independent_review_required": True}
    return {"payment_permitted": True, "finding": None,
            "independent_review_required": False}


def poi_equivocation(inp):
    equivocation = len(set(inp.get("signed_event_hashes", []))) > 1
    if equivocation:
        return {"equivocation_detected": True, "both_events_preserved": True,
                # PoI proves equivocation, not collusion: licensing consequences
                # require review by a competent authority (RM-4).
                "collusion_proven": False,
                "license_action": "requires_competent_authority_review"}
    return {"equivocation_detected": False, "both_events_preserved": True,
            "collusion_proven": False, "license_action": None}


def anti_collusion_signal(inp):
    indicators = (
        inp.get("risk_adjusted_pass_rates_nearly_identical") is True
        and inp.get("shared_clients_undisclosed") is True
    )
    # Indicators trigger investigation; they never prove an agreement (RM-4).
    triggered = indicators and not inp.get("independent_audit_completed")
    return {"investigation_triggered": triggered, "collusion_proven": False,
            "status": "Open" if triggered else "Clear"}


def quality_sanction(inp):
    recordable = (
        inp.get("material_failure_found") is True
        and inp.get("finding_supported_by_independent_evidence") is True
        and inp.get("notice_and_response_complete") is True
        and inp.get("decision_issuer_is_competent_psa") is True
        and inp.get("poI_finality_satisfied") is True
    )
    # PoI orders the record; it does not itself impose the sanction (RM-4).
    return {"decision_recordable": recordable,
            "sanction_stage": "published_proportionate_stage" if recordable else None,
            "protocol_imposes_sanction": False}


def continuity_transfer(inp):
    successor_ok = (
        inp.get("successor_license_active") is True
        and inp.get("successor_scope_matches") is True
    )
    if successor_ok:
        return {"transfer_permitted": True,
                "pending_challenge_preserved": bool(inp.get("pending_challenge_included")),
                # Continuity transfers records and duties; it never deems
                # compliance with requirements not yet assessed (RM-5).
                "compliance_deemed": False}
    if inp.get("fallback_available"):
        return {"transfer_permitted": True, "reason": "temporary_assignment",
                "pending_challenge_preserved": bool(inp.get("pending_challenge_included")),
                "compliance_deemed": False}
    return {"transfer_permitted": False, "result": "Open",
            "finding": "no_authorized_continuity_provider",
            "compliance_deemed": False}


OPERATIONS = {
    "scheme_validity": scheme_validity,
    "lpr_authorization": lpr_authorization,
    "procurement_eligibility": procurement_eligibility,
    "assessment_vs_decision": assessment_vs_decision,
    "challenge_review": challenge_review,
    "mutual_recognition": mutual_recognition,
    "lpr_selection": lpr_selection,
    "lpr_payment": lpr_payment,
    "poi_equivocation": poi_equivocation,
    "anti_collusion_signal": anti_collusion_signal,
    "quality_sanction": quality_sanction,
    "continuity_transfer": continuity_transfer,
}
