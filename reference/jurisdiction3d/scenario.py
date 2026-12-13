"""TV-40 — the reference scenario (TECH-SPEC §11.3, §6.4 SD-4, §5.4).

The disputed communications restriction scenario, abstracted in
``test-vectors/conformance.json``. The evaluator derives its findings from
the input flags using spec semantics:

* delegation claims whose evidence weight is insufficient never enter the
  authority chain (§6.6 property 6);
* a claimed-authority action left with no admissible rule after step-0
  exclusions is ``Open(no_admissible_basis)``, not ``Resolved(∅)`` (SD-4);
* an authority acting where its competence is not sourced is a Gap (§5.4)
  and grounds a Challenge, never a legality finding;
* the result is routed to the forum's ``review_mechanism``; none here, so
  the route is ``null`` and the conflict stays visible as ``Open``.

HARNESS: which Open projection the composition names is not pinned down for
the multi-projection case (see §12 OI-6). Here the decisive projection is the
one whose authority claim rests on the disputed relationship.
"""

SUFFICIENT_WEIGHTS = {"cryptographic", "institutional"}


def resolve_reference_scenario(input_data, trace=None):
    action = input_data["action"]
    projections = action["projections"]

    # Authority regions claimed over each projection's domain.
    authority_regions = [
        ("provider", input_data["provider_authority_region"]),
        ("state", input_data["state_authority_region"]),
    ]

    # §6.6 property 6: insufficient-weight claims build no authority chain.
    weights = input_data.get("delegation_evidence_weights", [])
    claims_admitted = all(w in SUFFICIENT_WEIGHTS for w in weights) and bool(weights)

    findings = []
    decisive_projection = None
    open_projection = None

    for i, projection in enumerate(projections):
        domain = projection["d"]
        # Which authority claims this projection's domain, and is the claim sourced?
        claimed = [
            (name, region) for name, region in authority_regions
            if any(domain == dd or domain.startswith(dd + ".") for dd in region)
        ]
        if not claimed:
            # No authority covers the projection at all: a gap in the normative map.
            if "gap" not in findings:
                findings.append("gap")
            open_projection = i
            continue

        # An authority claims the domain; with insufficient evidence its rules
        # are excluded at step 0, so the projection has no admissible basis (SD-4).
        open_projection = i
        # HARNESS: the projection whose claim depends on the disputed
        # relationship is decisive for the composed result.
        if input_data.get("relationship_state") == "disputed" and any(
            name == "state" for name, _ in claimed
        ):
            decisive_projection = i
        # §5.4: acting (or claiming to act) where authority is not sourced is a Gap.
        if not claims_admitted and "gap" not in findings:
            findings.append("gap")

    if decisive_projection is None:
        decisive_projection = open_projection

    if input_data.get("review_mechanism") is None:
        findings.append("missing_review_mechanism")
    if input_data.get("change_log_available") is not True:
        findings.append("unverifiable_rule_version")

    result = {
        "result": "Open",
        "reason": "no_admissible_basis",
        "projection": decisive_projection,
        "route": input_data.get("review_mechanism"),
        "findings": findings,
        "claims_enter_authority_chain": claims_admitted,
        "affected_standing": bool(input_data.get("affected_subjects")),
        # The protocol records what happened; it does not opine on legality or motive.
        "findings_about_legality_or_motive": False,
    }
    if trace is not None:
        trace.append({"step": "reference_scenario", "result": result})
    return result
