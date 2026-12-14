"""Independent conservation and activity checks for the Davies option at 25 °C."""

import itertools
import math
import unittest

from chemistry.mixing import mix, series

# These analytical families and constants are intentionally not imported from the solver.
ACIDS = {
    "acetic": (("CH3COOH", "CH3COO-"), (4.757,)),
    "phosphoric": (("H3PO4", "H2PO4-", "HPO4--", "PO4---"), (2.148, 7.199, 12.35)),
    "citric": (("C6H8O7", "C6H7O7-", "C6H6O7--", "C6H5O7---"), (3.128, 4.761, 6.396)),
}
FIXED = {
    "hydrochloric": ("Cl-",),
    "nitric": ("NO3-",),
    "water": (),
    "sodium-hydroxide": ("Na+",),
    "potassium-hydroxide": ("K+",),
    "sodium-chloride": ("Cl-", "Na+"),
    "potassium-chloride": ("Cl-", "K+"),
}
STOCKS = (*ACIDS, *FIXED, "ammonia")


class DaviesTests(unittest.TestCase):
    def test_reference_values(self):
        # Independent 60-digit multidimensional roots in log10 concentrations.
        # Unknowns were H+, OH- and every form of each weak electrolyte.
        # Equations were mass balances, electroneutrality and log mass action.
        # These are numerical regressions for the stated model, not measurements.
        cases = (
            ("hydrochloric", 0.02, "sodium-chloride", 0.08, 2.085381694731013, 0.050000000001482),
            ("acetic", 0.1, "sodium-hydroxide", 0.05, 4.692121665251763, 0.025023636210873),
            ("ammonia", 0.1, "hydrochloric", 0.05, 9.314865416202007, 0.025024019576099),
            ("phosphoric", 0.06, "potassium-hydroxide", 0.09, 6.926047501933339, 0.060000552274930),
            ("citric", 0.03, "ammonia", 0.06, 5.247485767099430, 0.047056180767993),
            ("water", 0, "water", 0, 7.0, 1.000370608891034e-7),
        )
        for a, ca, b, cb, target, strength in cases:
            with self.subTest(a=a, b=b):
                m = mix(a, ca, 50, b, cb, 50, davies=True)
                self.assertAlmostEqual(m.ph, target, delta=1e-8)
                self.assertAlmostEqual(m.ionic_strength, strength, delta=2e-9 * strength)

    def test_all_pairs_activity_and_conservation(self):
        for a, b in itertools.combinations_with_replacement(STOCKS, 2):
            with self.subTest(a=a, b=b):
                left = (a, 0 if a == "water" else 0.013, 45)
                right = (b, 0 if b == "water" else 0.019, 55)
                m = mix(*left, *right, davies=True)
                self.assertEqual(m.total_ml, 100)
                self.assertAlmostEqual(m.ph, mix(*right, *left, davies=True).ph, delta=1e-8)
                c = m.species
                for ion, value in c.items():
                    self.assertTrue(math.isfinite(value) and value > 0, ion)

                # Derive charges from analytical families, independently of ion labels.
                z = {"H+": 1, "OH-": -1}
                totals = {}
                for key, stock, volume in (left, right):
                    amount = stock * volume / 100
                    for family in FIXED.get(key, (key,)):
                        totals[family] = totals.get(family, 0.0) + amount
                for family, target in totals.items():
                    if family in ACIDS:
                        forms = ACIDS[family][0]
                        z.update({name: -j for j, name in enumerate(forms)})
                    elif family == "ammonia":
                        forms = ("NH3", "NH4+")
                        z.update({"NH3": 0, "NH4+": 1})
                    else:
                        forms = (family,)
                        z[family] = 1 if family in ("Na+", "K+") else -1
                    self.assertAlmostEqual(math.fsum(c[k] for k in forms), target, delta=1e-12)

                self.assertEqual(set(c), set(z))
                charge = math.fsum(c[k] * z[k] for k in c)
                self.assertLess(abs(charge), 1e-11)
                self.assertAlmostEqual(charge, m.residual, delta=1e-13)
                strength = math.fsum(c[k] * z[k] ** 2 for k in c) / 2
                self.assertAlmostEqual(strength, m.ionic_strength, delta=1e-12)

                root = math.sqrt(strength)
                log_gamma = -0.509 * (root / (1 + root) - 0.3 * strength)
                p = {k: -math.log10(c[k]) - z[k] ** 2 * log_gamma for k in c}
                self.assertAlmostEqual(m.ph, p["H+"], delta=1e-8)
                self.assertAlmostEqual(p["H+"] + p["OH-"], 14, delta=1e-8)
                if "ammonia" in totals:
                    self.assertAlmostEqual(p["NH4+"] + p["OH-"] - p["NH3"], 4.75, delta=1e-8)
                for key in totals.keys() & ACIDS.keys():
                    forms, pk = ACIDS[key]
                    for j, target in enumerate(pk):
                        measured = p["H+"] + p[forms[j + 1]] - p[forms[j]]
                        self.assertAlmostEqual(measured, target, delta=1e-8)

    def test_series_uses_requested_activity_model(self):
        args = ("acetic", 0.1, 50, "sodium-hydroxide", 0.05, 50)
        curve = series(*args, davies=True)
        self.assertEqual(curve[0][0], 0)
        self.assertEqual(curve[-1][0], 100)
        self.assertAlmostEqual(dict(curve)[50], 4.692121665251763, delta=1e-8)
        pure = mix("acetic", 0.1, 25, "acetic", 0.1, 25, davies=True)
        self.assertAlmostEqual(curve[0][1], pure.ph, delta=1e-8)
        self.assertTrue(all(x < u and y <= v for (x, y), (u, v) in itertools.pairwise(curve)))
        for x, y in curve[1::13]:
            self.assertAlmostEqual(y, mix(*args[:-1], x, davies=True).ph, delta=1e-8)


if __name__ == "__main__":
    unittest.main()
