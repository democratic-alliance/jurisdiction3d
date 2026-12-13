"""Unit tests for the Regulatory Markets profile evaluators (RM rules)."""

import sys
import unittest

sys.path.insert(0, ".")

from jurisdiction3d import markets  # noqa: E402


class MarketRulesTests(unittest.TestCase):
    def test_scheme_usable(self):
        scheme = {
            "id": "scheme:x", "version": 1, "legal_basis_evidenced": True,
            "scope_well_formed": True, "outcomes_versioned": True,
            "procedures_defined": True,
            "validity": {"from": "2026-01-01T00:00:00Z", "to": None},
        }
        out = markets.scheme_validity({"scheme": scheme,
                                       "forum_recognizes_issuer": True,
                                       "as_of": "2026-06-01T00:00:00Z"})
        self.assertEqual(out["result"], "Usable")

    def test_scheme_expired(self):
        scheme = {"id": "scheme:x", "version": 1, "legal_basis_evidenced": True,
                  "scope_well_formed": True, "outcomes_versioned": True,
                  "procedures_defined": True,
                  "validity": {"from": "2026-01-01T00:00:00Z",
                               "to": "2026-02-01T00:00:00Z"}}
        out = markets.scheme_validity({"scheme": scheme,
                                       "forum_recognizes_issuer": True,
                                       "as_of": "2026-06-01T00:00:00Z"})
        self.assertEqual(out["reason"], "scheme_not_in_force")

    def test_license_scope_must_stay_within_scheme(self):
        out = markets.lpr_authorization({
            "scheme_scope": {"jurisdiction": "J1", "domains": ["D2.a"],
                             "covered_actors": ["employer"]},
            "license": {"issuer_recognized": True, "active": True,
                        "valid_at_time": True, "jurisdiction": "J1",
                        "domains": ["D2.a", "D2.b"], "covered_actors": ["employer"]},
        })
        self.assertFalse(out["authorized"])

    def test_ineligible_selection_never_replaces_active(self):
        out = markets.lpr_selection({"eligible_lprs": ["obj:a"], "selected_lpr": "obj:b",
                                     "license_active": False, "scope_matches": True})
        self.assertTrue(out["active_selection_unchanged"])

    def test_poI_never_proves_collusion(self):
        out = markets.poi_equivocation({"signer": "obj:a", "sequence": 1,
                                        "signed_event_hashes": ["sha256:x", "sha256:y"]})
        self.assertTrue(out["equivocation_detected"])
        self.assertFalse(out["collusion_proven"])

    def test_continuity_never_deems_compliance(self):
        out = markets.continuity_transfer({
            "outgoing_lpr_status": "revoked", "successor_license_active": True,
            "successor_scope_matches": True, "transfer_snapshot_verified": True,
            "pending_challenge_included": True})
        self.assertTrue(out["transfer_permitted"])
        self.assertFalse(out["compliance_deemed"])
        self.assertTrue(out["pending_challenge_preserved"])


if __name__ == "__main__":
    unittest.main()
