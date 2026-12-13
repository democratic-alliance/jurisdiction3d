"""Cross-version taxonomy mapping (§2.1, OI-2)."""

import unittest

from jurisdiction3d import resolver
from jurisdiction3d.taxonomy import (
    DISJOINT, EQUIVALENT, NARROWER, UNKNOWN, WIDER,
    additive_compatible, contains_D_cross, mapped_relation, region_contains_cross,
)


def region(D, tid=None, version=None):
    r = {"D": D}
    if tid is not None:
        r["taxonomy"] = {"id": tid, "version": version}
    return r


def mapping(pairs, v_from=1, v_to=2):
    return {
        "id": "map:core-1-2", "version": 1,
        "from": {"taxonomy_id": "core", "version": v_from},
        "to": {"taxonomy_id": "core", "version": v_to},
        "pairs": pairs, "issuer": "auth:steward", "hash": "sha256:x",
    }


class MappedRelation(unittest.TestCase):
    def test_direct_and_inverse_orientation(self):
        m = mapping([{"a": "D2.finance", "b": "D2.payments", "relation": NARROWER}])
        self.assertEqual(mapped_relation(m, "D2.finance", "D2.payments"), NARROWER)
        self.assertEqual(mapped_relation(m, "D2.payments", "D2.finance"), WIDER)

    def test_unmapped_pair_is_none(self):
        m = mapping([{"a": "D2.finance", "b": "D2.payments", "relation": EQUIVALENT}])
        self.assertIsNone(mapped_relation(m, "D2.finance", "D2.property"))


class ContainsDCross(unittest.TestCase):
    def test_equivalent_and_narrower_subsume(self):
        m = mapping([
            {"a": "D2.finance", "b": "D2.fin", "relation": EQUIVALENT},
            {"a": "D2.finance.crypto", "b": "D2.fin", "relation": NARROWER},
        ])
        self.assertTrue(contains_D_cross(["D2.fin"], ["D2.finance"], m))
        self.assertTrue(contains_D_cross(["D2.fin"], ["D2.finance.crypto"], m))

    def test_wider_and_disjoint_are_definite_false(self):
        m = mapping([
            {"a": "D2.finance", "b": "D2.fin", "relation": WIDER},
            {"a": "D2.property", "b": "D2.fin", "relation": DISJOINT},
        ])
        self.assertFalse(contains_D_cross(["D2.fin"], ["D2.finance"], m))
        self.assertFalse(contains_D_cross(["D2.fin"], ["D2.property"], m))

    def test_unmapped_pair_is_unknown(self):
        m = mapping([{"a": "D2.finance", "b": "D2.fin", "relation": EQUIVALENT}])
        self.assertEqual(contains_D_cross(["D2.fin"], ["D2.property"], m), UNKNOWN)
        self.assertEqual(contains_D_cross(["D2.fin"], ["D2.finance"], None), UNKNOWN)


class RegionContainsCross(unittest.TestCase):
    def test_same_or_undeclared_refs_use_plain_containment(self):
        same = (region(["D2.finance"], "core", 1), region(["D2.finance.crypto"], "core", 1))
        undeclared = (region(["D2.finance"]), region(["D2.finance.crypto"]))
        for outer, inner in (same, undeclared):
            self.assertTrue(region_contains_cross(outer, inner, None))

    def test_cross_version_with_mapping(self):
        m = mapping([{"a": "D2.finance", "b": "D2.fin", "relation": EQUIVALENT}])
        self.assertTrue(region_contains_cross(
            region(["D2.fin"], "core", 2), region(["D2.finance"], "core", 1), m))

    def test_cross_version_unmapped_is_unknown(self):
        self.assertEqual(region_contains_cross(
            region(["D2.fin"], "core", 2), region(["D2.finance"], "core", 1), None),
            UNKNOWN)


class ResolverIntegration(unittest.TestCase):
    def test_region_contains_fail_closed_on_unmapped(self):
        self.assertFalse(resolver.region_contains(
            region(["D2.fin"], "core", 2), region(["D2.finance"], "core", 1), None))

    def test_region_contains_true_via_mapping(self):
        m = mapping([{"a": "D2.finance", "b": "D2.fin", "relation": EQUIVALENT}])
        self.assertTrue(resolver.region_contains(
            region(["D2.fin"], "core", 2), region(["D2.finance"], "core", 1), [m]))

    def test_cross_version_unmapped_flag(self):
        outer, inner = region(["D2.fin"], "core", 2), region(["D2.finance"], "core", 1)
        self.assertTrue(resolver.cross_version_unmapped(outer, inner, None))
        m = mapping([{"a": "D2.finance", "b": "D2.fin", "relation": EQUIVALENT}])
        self.assertFalse(resolver.cross_version_unmapped(outer, inner, [m]))
        # Same or undeclared refs never count as unmapped.
        self.assertFalse(resolver.cross_version_unmapped(
            region(["D2.finance"]), region(["D2.finance"]), None))


class AdditiveCompatibility(unittest.TestCase):
    def test_adding_leaves_and_roots_is_compatible(self):
        old = ["D2", "D2.finance"]
        new = ["D2", "D2.finance", "D2.finance.crypto", "D2.health"]
        self.assertEqual(additive_compatible(old, new), [])

    def test_removing_published_ancestor_is_a_violation(self):
        old = ["D2", "D2.finance", "D2.finance.crypto"]
        new = ["D2", "D2.finance.crypto"]
        self.assertEqual(additive_compatible(old, new), [{
            "node": "D2.finance.crypto",
            "reason": "published_ancestor_removed",
            "removed_ancestor": "D2.finance",
        }])

    def test_fully_removed_subtree_is_compatible(self):
        old = ["D2", "D2.finance", "D2.finance.crypto"]
        new = ["D2", "D2.health"]
        self.assertEqual(additive_compatible(old, new), [])


if __name__ == "__main__":
    unittest.main()
