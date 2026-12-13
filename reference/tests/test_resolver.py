"""Unit tests for the record-level resolver (TECH-SPEC §6)."""

import hashlib
import sys
import unittest

sys.path.insert(0, ".")

from jurisdiction3d import resolver  # noqa: E402


def region(d, sc=(2,), subject_classes=None, condition=None):
    s = {"subject_classes": subject_classes or ["natural_persons"],
         "factor_condition": condition}
    return {"D": d, "S": s, "Sc": list(sc)}


def authority(aid, **kw):
    base = {
        "id": aid, "parent": None, "region": region(["D2"]),
        "powers": ["license"], "validity": {"from": "2026-01-01T00:00:00Z", "to": None},
        "source": "statute", "source_evidence_weight": "institutional",
    }
    base.update(kw)
    return base


RULE_REGION = region(["D2.finance"])
ACTION = {
    "id": "act:1", "act_type": "token_sale", "target": "retail",
    "claimed_authority": True,
    # SD-2 (adopted): resolutions run only on attested projections.
    "attestation": {
        "attested_by": "sub:officer-1",
        "classifier_hash": "sha256:clf",
        "projections_hash": "sha256:proj",
    },
    "projections": [
        {"d": "D2.finance", "u": {"subject_classes": ["natural_persons"],
                                  "factors_holding": ["territory"]}, "sc": 2},
    ],
}
T = "2026-06-01T00:00:00Z"


def policy(**kw):
    base = {
        "id": "policy:1", "version": 3, "signed": True,
        "lifecycle": "active",
        "approval": {"approved_by": "obj:governing-body",
                     "approval_evidence": ["ev:approval-3"],
                     "time": "2026-01-01T00:00:00Z"},
        "validity": {"from": "2026-01-01T00:00:00Z", "to": None},
        "change_log": [
            {"version": 3, "summary": "initial published tables",
             "approved_by": "obj:governing-body", "time": "2026-01-01T00:00:00Z"},
        ],
        "root_sources": ["statute", "treaty", "court_order", "contract",
                         "membership", "protocol_governance"],
        "phi0": {"id": "phi0:1", "version": 1, "issuing_body": "obj:court",
                 "signed": True, "body_ref": "ref:phi0-1"},
        "precedence_rec": [], "proximity_weights": {"territory": 0.5},
        "max_chain_depth": 16, "dispute_mechanism": "obj:arbiter",
    }
    base.update(kw)
    return base


def snapshot(rules, authorities, relationships=None):
    snap = {"snapshot_id": "snap:1", "as_of": T, "rules": rules,
            "authorities": authorities, "relationships": relationships or []}
    return resolver.freeze_snapshot(snap)


def rule(rid, issuer, **kw):
    base = {
        "id": rid, "issuer": issuer, "version": 1, "layer": 1,
        "modality": "F", "region": RULE_REGION,
        "validity": {"from": "2026-01-01T00:00:00Z", "to": None},
    }
    base.update(kw)
    return base


class ResolverTests(unittest.TestCase):
    def test_resolved_single_rule(self):
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:ua"])
        self.assertTrue(decision["snapshot"].startswith("sha256:"))
        self.assertTrue(all("n" in e for e in trace))

    def test_mandatory_l1_beats_voluntary_l2(self):
        l2 = rule("rule:dao", "auth:dao", layer=2, modality="P",
                  consent_evidence="ev:1")
        snap = snapshot([rule("rule:ua", "auth:ua", mandatory=True), l2],
                        [authority("auth:ua"), authority("auth:dao", source="protocol_governance")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:ua"])
        self.assertTrue(any(e["step"] == "mandatory_over_voluntary" for e in trace))

    def test_proximity_decides_between_jurisdictions(self):
        # P (UA) vs F (X): an incompatible pair settled by proximity (step 4).
        other = rule("rule:x", "auth:x", modality="F",
                     region=region(["D2.finance"]), connecting_factors=["effects"])
        snap = snapshot([rule("rule:ua", "auth:ua", modality="P",
                              connecting_factors=["territory"]), other],
                        [authority("auth:ua"), authority("auth:x")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:ua"])
        self.assertTrue(any(e["step"] == "proximity" for e in trace))

    def test_compatible_rules_both_apply(self):
        # Two permissions from different jurisdictions are not a conflict.
        other = rule("rule:x", "auth:x", modality="P", region=region(["D2.finance"]))
        snap = snapshot([rule("rule:ua", "auth:ua", modality="P"), other],
                        [authority("auth:ua"), authority("auth:x")])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(sorted(decision["applicable"]), ["rule:ua", "rule:x"])

    def test_open_when_nothing_decides(self):
        a = rule("rule:a", "auth:a", modality="P")
        b = rule("rule:b", "auth:b", modality="F")
        snap = snapshot([a, b], [authority("auth:a"), authority("auth:b")])
        # Same proximity (both rules sit over the same factors): weights cancel out.
        pol = policy(proximity_weights={})
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "unresolved_conflict")
        self.assertEqual(decision["route"], "obj:arbiter")

    def test_time_prefers_later_version(self):
        v1 = rule("rule:v1", "auth:ua", version=1, modality="P")
        v2 = rule("rule:v2", "auth:ua", version=2, modality="F")
        snap = snapshot([v1, v2], [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:v2"])
        self.assertTrue(any(e["step"] == "time" for e in trace))

    def test_cyclic_precedence(self):
        pol = policy(precedence_rec=[{"over": "A", "under": "B"},
                                     {"over": "B", "under": "A"}])
        snap = snapshot([], [])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "cyclic_precedence")

    def test_no_admissible_basis_sd4(self):
        # Issuer chain exists but evidence is insufficient: rule excluded at step 0.
        weak = authority("auth:weak", source_evidence_weight="public_party_statement")
        snap = snapshot([rule("rule:w", "auth:weak")], [weak])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")

    def test_d0_grant_required(self):
        d0auth = authority("auth:d0", region=region(["D0.privacy"]))
        snap = snapshot([rule("rule:p", "auth:d0", region=region(["D0.privacy"]))],
                        [d0auth])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")

    def test_determinism_byte_identical_sigma(self):
        rules = [rule("rule:ua", "auth:ua"),
                 rule("rule:x", "auth:x", modality="P", region=region(["D2.finance"]))]
        authorities = [authority("auth:ua"), authority("auth:x")]
        pol = policy(proximity_weights={})

        def run():
            snap = snapshot(list(rules), list(authorities))
            decision, trace = resolver.resolve(ACTION, T, snap, pol)
            return resolver.canonical_bytes({"decision": decision, "sigma": trace})

        self.assertEqual(run(), run())

    def test_scope_escalation_invalidates_child(self):
        # Child claims the whole of D2 while the parent holds only D2.finance.
        parent = authority("auth:p", region=region(["D2.finance"]))
        child = authority("auth:c", parent="auth:p", region=region(["D2"]),
                          delegation_evidence_weight="institutional",
                          validity={"from": "2026-01-01T00:00:00Z", "to": None})
        ok, reason = resolver.valid_authority(child, [parent, child], policy())
        self.assertFalse(ok)
        self.assertEqual(reason, "scope_escalation")

    def test_legitimate_narrowing_is_valid(self):
        # A child may hold a strictly narrower region than its parent.
        parent = authority("auth:p")
        child = authority("auth:c", parent="auth:p", region=region(["D2.finance"]),
                          delegation_evidence_weight="institutional",
                          validity={"from": "2026-01-01T00:00:00Z", "to": None})
        ok, reason = resolver.valid_authority(child, [parent, child], policy())
        self.assertTrue(ok, reason)


    def test_sigma_envelope_sealed(self):
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        sigma = decision["sigma"]
        # §7.1 envelope fields.
        for key in ("sigma_id", "action", "as_of", "snapshot", "policy",
                    "entries", "findings", "result", "hash"):
            self.assertIn(key, sigma)
        self.assertEqual(sigma["result"], "Resolved")
        self.assertEqual(sigma["action"], "act:1")
        # The hash seals the envelope without the hash field itself.
        body = {k: v for k, v in sigma.items() if k != "hash"}
        self.assertEqual("sha256:" + __import__("hashlib").sha256(
            resolver.canonical_bytes(body)).hexdigest(), sigma["hash"])
        # sigma_id derives from the id-less body.
        idless = dict(body, sigma_id=None)
        self.assertEqual(
            sigma["sigma_id"],
            "sigma:" + hashlib.sha256(resolver.canonical_bytes(idless)).hexdigest()[:16])

    def test_findings_record_absences(self):
        pol = policy(dispute_mechanism=None)
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        types = {f["type"] for f in decision["sigma"]["findings"]}
        self.assertIn("missing_review_mechanism", types)
        self.assertIn("unverifiable_rule_version", types)


    def test_preference_cycle_is_open(self):
        # a ≻ b (proximity), b ≻ c (precedence), c ≻ a (specificity): a
        # Condorcet cycle in the induced preference relation — outcome is Open.
        a = rule("rule:a", "auth:a", modality="O", connecting_factors=["territory"])
        b = rule("rule:b", "auth:b", modality="O", connecting_factors=[])
        c = rule("rule:c", "auth:c", modality="F",
                 region=region(["D2.finance.crypto"]), connecting_factors=["territory"])
        snap = snapshot([a, b, c],
                        [authority("auth:a"), authority("auth:b"), authority("auth:c")])
        pol = policy(proximity_weights={"territory": 0.5},
                     precedence_rec=[{"over": "rule:b", "under": "rule:c"}])
        # All three regions must cover the action for the pairs to form.
        action = dict(ACTION, projections=[
            {"d": "D2.finance.crypto",
             "u": {"subject_classes": ["natural_persons"],
                   "factors_holding": ["territory"]}, "sc": 2}])
        decision, _ = resolver.resolve(action, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "preference_cycle")
        self.assertEqual(decision["candidates"], ["rule:a", "rule:b", "rule:c"])

    def test_acyclic_preferences_resolve(self):
        # Same, but π(c) < π(a): a ≻ c instead of c ≻ a — no cycle, a survives.
        a = rule("rule:a", "auth:a", modality="O", connecting_factors=["territory"])
        b = rule("rule:b", "auth:b", modality="O", connecting_factors=[])
        c = rule("rule:c", "auth:c", modality="F",
                 region=region(["D2.finance.crypto"]), connecting_factors=[])
        snap = snapshot([a, b, c],
                        [authority("auth:a"), authority("auth:b"), authority("auth:c")])
        pol = policy(proximity_weights={"territory": 0.5},
                     precedence_rec=[{"over": "rule:b", "under": "rule:c"}])
        action = dict(ACTION, projections=[
            {"d": "D2.finance.crypto",
             "u": {"subject_classes": ["natural_persons"],
                   "factors_holding": ["territory"]}, "sc": 2}])
        decision, _ = resolver.resolve(action, T, snap, pol)
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:a"])

    def test_unattributed_action_is_flagged(self):
        # No claimed authority and no applicable rule: Resolved(∅) with a Σ flag.
        elsewhere = rule("rule:x", "auth:x", region=region(["D1.other"]))
        snap = snapshot([elsewhere], [authority("auth:x")])
        action = dict(ACTION, claimed_authority=False)
        decision, trace = resolver.resolve(action, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], [])
        self.assertTrue(any(e["step"] == "unattributed_action_flag" for e in trace))
        types = {f["type"] for f in decision["sigma"]["findings"]}
        self.assertIn("unattributed_action", types)

    def test_condition_expr_is_unsupported(self):
        # SD-3 stage 1: `condition.expr` is not normative; fail closed.
        conditional = rule("rule:x", "auth:x",
                           condition={"expr": "context.amount > 1000"})
        snap = snapshot([conditional], [authority("auth:x")])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "unsupported_condition_language")

    def test_factor_condition_still_supported(self):
        # SD-3 stage 1: the factor grammar remains the normative language.
        conditional = rule("rule:x", "auth:x", modality="F",
                           condition={"all_of": ["territory"]})
        snap = snapshot([conditional], [authority("auth:x")])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")


    def test_unsigned_policy_unavailable(self):
        # OI-3 (§13.2): an unsigned ForumPolicy is unavailable, fail-closed.
        pol = policy()
        del pol["signed"]
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "policy_unavailable")
        types = {f["type"] for f in decision["sigma"]["findings"]}
        self.assertIn("policy_unavailable", types)

    def test_phi0_unavailable(self):
        # OI-8 (§13.2): step 1 cannot pass silently without a usable Phi0Record.
        pol = policy(phi0=None)
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "phi0_unavailable")

    def test_phi0_excludes_violating_rule(self):
        # OI-8 (§13.2): with a usable record, step 1 excludes the violator.
        bad = rule("rule:bad", "auth:ua", violates_phi0=True)
        snap = snapshot([rule("rule:ua", "auth:ua"), bad], [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:ua"])
        self.assertTrue(any(e["step"] == "d0_core" and
                            e.get("inputs") and e["inputs"][0]["rule"] == "rule:bad"
                            for e in trace))

    def test_missing_attestation_open(self):
        # SD-2 (adopted): unattested projections never reach resolution; the
        # default is required, a forum policy may relax it per action class.
        pol = policy()
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        unattested = {k: v for k, v in ACTION.items() if k != "attestation"}
        decision, _ = resolver.resolve(unattested, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "missing_attestation")
        types = {f["type"] for f in decision["sigma"]["findings"]}
        self.assertIn("missing_attestation", types)

    def test_policy_may_relax_attestation(self):
        # SD-2 (adopted): the forum policy MAY relax per action class.
        pol = policy(attestation_required=False)
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        unattested = {k: v for k, v in ACTION.items() if k != "attestation"}
        decision, _ = resolver.resolve(unattested, T, snap, pol)
        self.assertEqual(decision["result"], "Resolved")

    def test_attested_projections_resolve(self):
        # SD-2 (adopted): a complete attestation record lets resolution run.
        pol = policy()
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Resolved")
        self.assertTrue(any(e["step"] == "attestation_check" and
                            e["outcome"] == "admitted" for e in trace))
        self.assertTrue(any(e["step"] == "attestation_check" and
                            e["outcome"] == "admitted" for e in trace))

    def test_unapproved_policy(self):
        # §13.6.3 check 2: non-draft records need an approval block.
        pol = policy()
        del pol["approval"]
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "policy_unapproved")

    def test_policy_not_in_force(self):
        # §13.6.3 check 3: as_of must fall inside the policy validity window.
        pol = policy(validity={"from": "2026-01-01T00:00:00Z",
                               "to": "2026-02-01T00:00:00Z"})
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "policy_not_in_force")

    def test_policy_without_change_log_entry(self):
        # §13.6.3 check 4: the change log must cover the record's own version.
        pol = policy(change_log=[{"version": 2, "summary": "older tables",
                                  "approved_by": "obj:governing-body",
                                  "time": "2025-06-01T00:00:00Z"}])
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "policy_unavailable")


if __name__ == "__main__":
    unittest.main()
