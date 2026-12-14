"""Regression checks for ideal aqueous equilibria at 25 °C."""

import itertools
import math
import unittest

from chemistry.mixing import mix
from chemistry.model import CATALOG, ph

REAGENTS = (
    "hydrochloric",
    "nitric",
    "acetic",
    "ammonia",
    "phosphoric",
    "citric",
    "sodium-hydroxide",
    "potassium-hydroxide",
)
SALTS = ("sodium-chloride", "potassium-chloride")
ALL = (*REAGENTS, *SALTS, "water")


class MixingTests(unittest.TestCase):
    def test_strong_neutralization_and_dilute_limit(self):
        # The positive root of x² - |excess| x - Kw = 0 is the larger ion level.
        for ca, va, cb, vb in (
            (0.1, 25, 0.1, 25),
            (0.08, 25, 0.02, 100),
            (0.1, 30, 0.1, 22),
            (0.01, 20, 0.1, 50),
            (1e-7, 0.001, 1e-7, 10000),
            (0.1, 10.00001, 0.1, 10),
        ):
            with self.subTest(ca=ca, va=va, cb=cb, vb=vb):
                m = mix("hydrochloric", ca, va, "sodium-hydroxide", cb, vb)
                excess = (ca * va - cb * vb) / (va + vb)
                x = (abs(excess) + math.hypot(excess, 2e-7)) / 2
                expected = -math.log10(x) if excess >= 0 else 14 + math.log10(x)
                self.assertAlmostEqual(m.ph, expected, delta=1e-8)
                self.assertAlmostEqual(m.ionic_strength, x + min(ca * va, cb * vb) / (va + vb), delta=1e-10)

    def test_neutral_chlorides_and_water(self):
        for a, b in itertools.product((*SALTS, "water"), repeat=2):
            with self.subTest(a=a, b=b):
                ca, cb = (0 if a == "water" else 0.01), (0 if b == "water" else 0.04)
                m = mix(a, ca, 75, b, cb, 25)
                self.assertAlmostEqual(m.ph, 7.0, delta=1e-8)
                self.assertAlmostEqual(m.ionic_strength, 0.75 * ca + 0.25 * cb + 1e-7, delta=1e-10)

    def test_buffers_equivalence_and_multiple_steps(self):
        # Independent 40-digit reference roots using explicit speciation polynomials.
        # For H3A, D = H³ + K1 H² + K1 K2 H + K1 K2 K3. Multipliers of the four
        # terms are 0,1,2,3 in charge balance and 0,1,4,9 in ionic strength.
        cases = (
            ("acetic", "sodium-hydroxide", 50, 4.757455476434, 0.033350813458),
            ("acetic", "sodium-hydroxide", 100, 8.728037780898, 0.050000001871),
            ("acetic", "ammonia", 100, 7.003498751588, 0.049718251990),
            ("phosphoric", "potassium-hydroxide", 100, 4.702540066918, 0.050178297105),
            ("phosphoric", "potassium-hydroxide", 150, 7.198998262147, 0.080000287460),
            ("phosphoric", "potassium-hydroxide", 200, 9.662453398113, 0.100022102242),
            ("phosphoric", "potassium-hydroxide", 300, 12.175471787650, 0.120042919188),
            ("citric", "sodium-hydroxide", 150, 4.761751400596, 0.080942619436),
            ("citric", "sodium-hydroxide", 300, 9.396766882849, 0.149950136659),
            ("citric", "ammonia", 100, 3.947133939246, 0.056053789759),
        )
        for acid, base, vb, target, strength in cases:
            with self.subTest(acid=acid, base=base, vb=vb):
                m = mix(acid, 0.1, 100, base, 0.1, vb)
                self.assertAlmostEqual(m.ph, target, delta=1e-8)
                self.assertAlmostEqual(m.ionic_strength, strength, delta=1e-10)

    def test_same_reagent_or_dilution_matches_single_solution(self):
        for a, ca in itertools.product(REAGENTS, (1e-7, 0.001, 0.1)):
            for b, cb in ((a, 0.02), ("water", 0), ("potassium-chloride", 0.02)):
                with self.subTest(a=a, ca=ca, b=b):
                    m = mix(a, ca, 20, b, cb, 80)
                    target = ph(CATALOG[a], ca * 0.2 + (cb * 0.8 if b == a else 0))
                    self.assertAlmostEqual(m.ph, target, delta=1e-8)

    def test_all_pairs_preserve_order_independence_and_balance(self):
        for a, b in itertools.combinations_with_replacement(ALL, 2):
            with self.subTest(a=a, b=b):
                left = (a, 0 if a == "water" else 0.007, 25.5)
                right = (b, 0 if b == "water" else 0.032, 48)
                m, reverse = mix(*left, *right), mix(*right, *left)
                self.assertEqual(m.total_ml, 73.5)
                self.assertAlmostEqual(m.ph, reverse.ph, delta=1e-8)
                self.assertAlmostEqual(m.ionic_strength, reverse.ionic_strength, delta=1e-10)
                self.assertGreater(m.ionic_strength, 0)
                self.assertLess(abs(m.residual), 1e-11)
                self.assertEqual(set(m.species), set(reverse.species))
                for ion, value in m.species.items():
                    self.assertTrue(math.isfinite(value) and value >= 0, ion)
                    self.assertAlmostEqual(value, reverse.species[ion], delta=1e-10)
                h = m.species["H+"]
                self.assertAlmostEqual(h * m.species["OH-"], 1e-14, delta=1e-22)
                self.assertAlmostEqual(-math.log10(h), m.ph, delta=1e-8)

    def test_invalid_inputs_in_either_position(self):
        valid = ("sodium-chloride", 0.03, 50)
        invalid = [("unknown", 0.01, 50), ("water", 1e-7, 50), ("water", -1, 50)]
        invalid += [("acetic", c, 50) for c in (-1, 0, 9.99e-8, 0.10001, math.nan, math.inf)]
        invalid += [("nitric", 0.01, v) for v in (-1, 0, 0.00099, 10001, math.nan, math.inf)]
        for bad in invalid:
            for a, b in ((bad, valid), (valid, bad)):
                with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                    mix(*a, *b)


if __name__ == "__main__":
    unittest.main()
