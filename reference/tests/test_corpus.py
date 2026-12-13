"""T-6 corpus test (TECH-SPEC §13.5 OI-1): S/Sc orthogonality."""

import json
import os
import sys
import unittest

sys.path.insert(0, ".")

from corpus_t6 import canonical_condition, canonical_S, check  # noqa: E402

CORPUS_PATH = os.path.join(os.path.dirname(__file__), "..", "..",
                           "test-vectors", "corpus-t6.json")


def load_corpus():
    with open(CORPUS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["entries"]


def entry(eid, D, S, Sc):
    return {"id": eid, "instrument": eid, "authority": "x",
            "D": D, "S": S, "Sc": Sc}


S_PERSONS = {"subject_classes": ["natural_persons"],
             "factor_condition": "territory"}


class CanonicalSTests(unittest.TestCase):
    def test_leaf_and_single_alternative_are_equivalent(self):
        self.assertEqual(canonical_condition("territory"),
                         canonical_condition({"any_of": ["territory"]}))

    def test_operator_order_and_duplicates_are_irrelevant(self):
        a = {"any_of": ["territory", "effects"]}
        b = {"any_of": ["effects", "territory"]}
        self.assertEqual(canonical_condition(a), canonical_condition(b))

    def test_canonical_S_covers_classes_and_condition(self):
        self.assertEqual(
            canonical_S({"subject_classes": ["b", "a"], "factor_condition": None}),
            (("a", "b"), ((),)))


class CorpusT6Tests(unittest.TestCase):
    def test_published_corpus_is_orthogonal(self):
        verdict = check(load_corpus())
        self.assertTrue(verdict["orthogonal"], verdict)
        self.assertEqual(verdict["sc_coverage"], [0, 1, 2, 3])
        self.assertTrue(verdict["minimal_pairs_same_D_S_different_Sc"])
        self.assertTrue(verdict["pairs_same_Sc_different_D"])
        self.assertEqual(verdict["validation_errors"], [])

    def test_same_D_S_different_Sc_is_detected(self):
        corpus = [
            entry("a", ["D2.finance"], S_PERSONS, [1]),
            entry("b", ["D2.finance"], S_PERSONS, [3]),
            entry("c", ["D0"], S_PERSONS, [1]),
            entry("d", ["D2.labour"], S_PERSONS, [0]),
            entry("e", ["D2.property"], S_PERSONS, [2]),
        ]
        verdict = check(corpus)
        self.assertTrue(verdict["orthogonal"])
        self.assertEqual(len(verdict["minimal_pairs_same_D_S_different_Sc"]), 1)

    def test_corpus_without_scale_variation_is_not_orthogonal(self):
        corpus = [
            entry("a", ["D2.finance"], S_PERSONS, [1]),
            entry("b", ["D2.finance"], S_PERSONS, [1]),
        ]
        verdict = check(corpus)
        self.assertFalse(verdict["orthogonal"])

    def test_missing_scale_coverage_is_not_orthogonal(self):
        corpus = [
            entry("a", ["D2.finance"], S_PERSONS, [1]),
            entry("b", ["D2.finance"], S_PERSONS, [2]),
            entry("c", ["D2.property"], S_PERSONS, [3]),
        ]
        self.assertFalse(check(corpus)["orthogonal"])
        corpus.append(entry("d", ["D2.labour"], S_PERSONS, [0]))
        # Still incomplete: no same-Sc/different-D pair exists yet.
        self.assertFalse(check(corpus)["orthogonal"])
        corpus.append(entry("e", ["D0"], S_PERSONS, [2]))
        self.assertTrue(check(corpus)["orthogonal"])

    def test_identical_sc_different_d_pair_is_required(self):
        corpus = [
            entry("a", ["D2.finance"], S_PERSONS, [1]),
            entry("b", ["D2.finance"], S_PERSONS, [2]),
            entry("c", ["D0"], S_PERSONS, [2]),
            entry("d", ["D0"], S_PERSONS, [0]),
            entry("e", ["D2.property"], S_PERSONS, [3]),
        ]
        verdict = check(corpus)
        self.assertTrue(verdict["orthogonal"])
        self.assertEqual(len(verdict["pairs_same_Sc_different_D"]), 1)
        corpus[2]["D"] = ["D2.finance"]  # no same-Sc/different-D pair left
        verdict = check(corpus)
        self.assertFalse(verdict["orthogonal"])
        # The D→Sc minimal pairs survive; only the reverse direction broke.
        self.assertTrue(verdict["minimal_pairs_same_D_S_different_Sc"])
        self.assertEqual(verdict["pairs_same_Sc_different_D"], [])

    def test_invalid_entries_fail_validation(self):
        corpus = [entry("a", ["X9.bad"], S_PERSONS, [7])]
        verdict = check(corpus)
        self.assertFalse(verdict["orthogonal"])
        self.assertTrue(verdict["validation_errors"])


if __name__ == "__main__":
    unittest.main()
