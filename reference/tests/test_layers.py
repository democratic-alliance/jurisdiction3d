"""OI-5 (§13.5): L3 as a Relationship kind, λ = {1, 2, 4, 5}."""

import sys
import unittest

sys.path.insert(0, ".")

from jurisdiction3d import cascade, resolver  # noqa: E402
from tests.test_resolver import ACTION, T, authority, policy, rule, snapshot  # noqa: E402


class ReservedLayer3(unittest.TestCase):
    def test_layer_3_rule_is_not_admissible(self):
        snap = snapshot([rule("rule:l3", "auth:ua", layer=3)],
                        [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertEqual(decision["reason"], "no_admissible_basis")
        self.assertTrue([e for e in trace
                         if e.get("reason") == "reserved_layer_3"])

    def test_layers_1_2_4_5_remain_admissible(self):
        for layer in (1, 2, 4, 5):
            kw = {"consent_evidence": ["ev:consent"]} if layer >= 2 else {}
            snap = snapshot([rule("rule:x", "auth:ua", layer=layer, **kw)],
                            [authority("auth:ua")])
            decision, _ = resolver.resolve(ACTION, T, snap, policy())
            self.assertEqual(decision["result"], "Resolved", layer)

    def test_layer_check_cascade_branch(self):
        self.assertEqual(
            cascade.resolve({"layer_check": {"layer": 3}}),
            {"admissible": False, "reason": "reserved_layer_3"})
        self.assertEqual(
            cascade.resolve({"layer_check": {"layer": 2}}),
            {"admissible": True, "reason": None})


class MigrationMapping(unittest.TestCase):
    def test_migrate_layer3_maps_to_layer2_plus_relationship(self):
        original = {"id": "rule:l3", "layer": 3,
                    "collision_clause": "ref:cc-1"}
        migrated, relationship = cascade.migrate_layer3(original)
        self.assertEqual(migrated["layer"], 2)
        self.assertEqual(migrated["id"], "rule:l3")
        self.assertEqual(relationship, {
            "kind": "religious_ethical",
            "rules": ["rule:l3"],
            "collision_clause": "ref:cc-1",
        })
        # The original record is not mutated.
        self.assertEqual(original["layer"], 3)

    def test_custom_kind(self):
        _, relationship = cascade.migrate_layer3(
            {"id": "rule:l3", "layer": 3}, kind="community_standard")
        self.assertEqual(relationship["kind"], "community_standard")

    def test_migrated_rule_requires_consent(self):
        # layer 2 is voluntary: the resolver requires consent evidence.
        migrated, _ = cascade.migrate_layer3({"id": "rule:l3", "layer": 3})
        snap = snapshot([rule(migrated["id"], "auth:ua", layer=migrated["layer"])],
                        [authority("auth:ua")])
        decision, trace = resolver.resolve(ACTION, T, snap, policy())
        self.assertEqual(decision["result"], "Open")
        self.assertTrue([e for e in trace
                         if e.get("reason") == "missing_consent_evidence"])

    def test_cascade_migration_branch(self):
        result = cascade.resolve({"layer3_rule": {"id": "rule:l3", "layer": 3}})
        self.assertEqual(result["migrated"]["layer"], 2)
        self.assertEqual(result["relationship"]["kind"], "religious_ethical")


if __name__ == "__main__":
    unittest.main()
