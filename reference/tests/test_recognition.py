"""Forum-level recognition of Authority status (TECH-SPEC §13.5, OI-4)."""

import sys
import unittest

sys.path.insert(0, ".")

from jurisdiction3d import recognition, resolver  # noqa: E402
from tests.test_resolver import ACTION, T, authority, policy, region, rule, snapshot  # noqa: E402


RESTRICTIVE = {"statuses": [{"status": "partially_recognized"}]}


class RecognitionUnit(unittest.TestCase):
    def test_absent_rules_are_permissive(self):
        self.assertTrue(recognition.admissible("disputed", None, 1, []))

    def test_status_absent_from_rules_is_inadmissible(self):
        self.assertFalse(recognition.admissible("disputed", RESTRICTIVE, 1, []))

    def test_listed_status_admitted_for_any_layer_by_default(self):
        self.assertTrue(recognition.admissible(
            "partially_recognized", RESTRICTIVE, 2, ["create_rule"]))

    def test_layer_restriction(self):
        rules = {"statuses": [{"status": "disputed", "layers": [1]}]}
        self.assertTrue(recognition.admissible("disputed", rules, 1, []))
        self.assertFalse(recognition.admissible("disputed", rules, 2, []))

    def test_power_restriction(self):
        rules = {"statuses": [{"status": "disputed", "powers": ["certify"]}]}
        self.assertTrue(recognition.admissible("disputed", rules, 1, ["certify"]))
        self.assertFalse(recognition.admissible("disputed", rules, 1, ["license"]))

    def test_status_flag(self):
        self.assertIsNone(recognition.status_flag(None))
        self.assertIsNone(recognition.status_flag("recognized"))
        self.assertEqual(recognition.status_flag("disputed"),
                         "authority_status:disputed")

    def test_status_claim_requires_evidence(self):
        self.assertTrue(recognition.status_evidence_ok({"status": None}))
        self.assertTrue(recognition.status_evidence_ok(
            {"status": "recognized"}))
        self.assertFalse(recognition.status_evidence_ok({"status": "disputed"}))
        self.assertTrue(recognition.status_evidence_ok(
            {"status": "disputed", "status_evidence": ["ev:1"]}))


class ResolverIntegration(unittest.TestCase):
    def test_default_permissive_passes_with_sigma_flag(self):
        snap = snapshot([rule("rule:ua", "auth:ua")],
                        [authority("auth:ua", status="disputed",
                                   status_evidence=["ev:1"])])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Resolved")
        flags = [e for e in trace if e["step"] == "recognition_flag"]
        self.assertEqual(len(flags), 1)
        self.assertEqual(flags[0]["reason"], "authority_status:disputed")

    def test_restrictive_rules_exclude_the_rule(self):
        snap = snapshot([rule("rule:ua", "auth:ua")],
                        [authority("auth:ua", status="disputed",
                                   status_evidence=["ev:1"])])
        pol = policy(recognition_rules={"statuses": [{"status": "recognized"}]})
        decision, trace = resolver.resolve(ACTION, T, snap, pol)
        # SD-4: a claimed-authority action with no admissible rule is Open.
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")
        excluded = [e for e in trace if e.get("reason") ==
                    "issuer_status_not_recognized"]
        self.assertTrue(excluded)

    def test_listed_status_passes_without_flag_exclusion(self):
        snap = snapshot([rule("rule:ua", "auth:ua")],
                        [authority("auth:ua", status="partially_recognized",
                                   status_evidence=["ev:1"])])
        pol = policy(recognition_rules=RESTRICTIVE)
        decision, trace = resolver.resolve(ACTION, T, snap, pol)
        self.assertEqual(decision["applicable"], ["rule:ua"])

    def test_status_claim_without_evidence_invalidates_the_chain(self):
        snap = snapshot([rule("rule:ua", "auth:ua")],
                        [authority("auth:ua", status="disputed")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")
        self.assertTrue([e for e in trace
                         if e.get("reason", "").endswith("missing_status_evidence")])


if __name__ == "__main__":
    unittest.main()
