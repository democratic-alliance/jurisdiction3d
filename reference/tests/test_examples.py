"""Worked examples: every example file resolves to its expected outcome."""

import glob
import os
import sys
import unittest

sys.path.insert(0, ".")

EXAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "..", "examples")


class ExamplesTest(unittest.TestCase):
    def test_every_example_passes(self):
        sys.path.insert(0, os.path.join(EXAMPLES_DIR))
        try:
            from run_examples import run_example
        finally:
            sys.path.pop(0)
        files = sorted(f for f in glob.glob(os.path.join(EXAMPLES_DIR, "*.json")))
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            with self.subTest(example=os.path.basename(path)):
                ok, decision, _trace, checks = run_example(path)
                self.assertTrue(
                    ok,
                    "%s: %s" % (path, [w for w, p in checks if not p]))


if __name__ == "__main__":
    unittest.main()
