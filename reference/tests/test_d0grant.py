"""D0 grant records (TECH-SPEC §5.2.1, §13.5 OI-2d / F-2)."""

import sys
import unittest

sys.path.insert(0, ".")

from jurisdiction3d import resolver  # noqa: E402
from jurisdiction3d.d0grant import validate  # noqa: E402
from tests.test_resolver import ACTION, T, authority, policy, region, rule, snapshot  # noqa: E402

AS_OF = "2026-06-01T00:00:00Z"


def grant(**kw):
    base = {
        "id": "grant:d0:1", "version": 1, "lifecycle": "active",
        "grantee": "auth:d0", "taxonomy": {"taxonomy_id": "dom-taxonomy", "version": 4},
        "domains": ["D0.privacy"], "basis": "statute",
        "basis_evidence": ["ev:statute-1"],
        "approved_by": "obj:d0-steward", "approval_evidence": ["ev:ap-1"],
        "validity": {"from": "2026-01-01T00:00:00Z", "to": None},
    }
    base.update(kw)
    return base


def d0_authority(**kw):
    return authority("auth:d0", region=region(["D0.privacy"]), **kw)


ACTION_D0 = {
    "id": "act:d0", "act_type": "records_processing", "target": "citizens",
    "claimed_authority": True,
    "attestation": {
        "attested_by": "sub:officer-1",
        "classifier_hash": "sha256:clf",
        "projections_hash": "sha256:proj",
    },
    "projections": [
        {"d": "D0.privacy", "u": {"subject_classes": ["natural_persons"],
                                  "factors_holding": ["territory"]}, "sc": 2},
    ],
}


class D0GrantValidation(unittest.TestCase):
    def test_valid_grant_passes(self):
        ok, reason = validate(grant(), d0_authority(), AS_OF)
        self.assertTrue(ok, reason)

    def test_root_domain_is_covered_by_its_children(self):
        # d ⊑ g: a grant over D0 covers every D0.* path.
        ok, reason = validate(grant(domains=["D0"]), d0_authority(), AS_OF)
        self.assertTrue(ok, reason)

    def test_each_check_fails_closed(self):
        cases = [
            (grant(lifecycle="revoked"), "d0_grant_unavailable"),
            (grant(lifecycle="draft"), "d0_grant_unavailable"),
            (grant(grantee="auth:other"), "d0_grant_mismatch"),
            (grant(domains=["D0.liberty"]), "d0_grant_scope_mismatch"),
            (grant(validity={"from": "2026-07-01T00:00:00Z", "to": None}),
             "d0_grant_not_in_force"),
            (grant(validity={"from": "2026-01-01T00:00:00Z",
                             "to": "2026-02-01T00:00:00Z"}),
             "d0_grant_not_in_force"),
            (grant(basis="contract"), "d0_grant_unsupported"),
            (grant(basis_evidence=[]), "d0_grant_unsupported"),
            ("ev:legacy-reference", "d0_grant_malformed"),
        ]
        for g, expected in cases:
            ok, reason = validate(g, d0_authority(), AS_OF)
            self.assertFalse(ok, expected)
            self.assertEqual(reason, expected)

    def test_validity_check_skipped_without_as_of(self):
        ok, reason = validate(grant(validity={"from": "2027-01-01T00:00:00Z",
                                              "to": None}),
                               d0_authority(), None)
        self.assertTrue(ok, reason)


class ResolverIntegration(unittest.TestCase):
    def test_root_with_valid_grant_is_valid(self):
        snap = snapshot([rule("rule:p", "auth:d0", region=region(["D0.privacy"]))],
                        [d0_authority(d0_grant=grant(domains=["D0"]))])
        decision, trace = resolver.resolve(ACTION_D0, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        self.assertEqual(decision["applicable"], ["rule:p"])

    def test_root_with_revoked_grant_is_invalid_fail_closed(self):
        snap = snapshot([rule("rule:p", "auth:d0", region=region(["D0.privacy"]))],
                        [d0_authority(d0_grant=grant(lifecycle="revoked"))])
        decision, trace = resolver.resolve(ACTION_D0, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")
        self.assertTrue([e for e in trace
                         if e.get("reason", "").endswith("d0_grant_unavailable")])

    def test_scope_mismatch_is_detected(self):
        snap = snapshot([rule("rule:p", "auth:d0", region=region(["D0.privacy"]))],
                        [d0_authority(d0_grant=grant(domains=["D0.liberty"]))])
        decision, trace = resolver.resolve(ACTION_D0, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertTrue([e for e in trace
                         if e.get("reason", "").endswith("d0_grant_scope_mismatch")])

    def test_authority_without_D0_needs_no_grant(self):
        snap = snapshot([rule("rule:ua", "auth:ua")], [authority("auth:ua")])
        decision, _ = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")

    def test_missing_grant_still_fails(self):
        snap = snapshot([rule("rule:p", "auth:d0", region=region(["D0.privacy"]))],
                        [d0_authority()])
        decision, _ = resolver.resolve(ACTION_D0, T, snap, policy())
        self.assertEqual(decision["result"], "Open")


if __name__ == "__main__":
    unittest.main()
