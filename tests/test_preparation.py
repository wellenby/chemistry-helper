"""Numerical reference cases and invalid-input tests for solution arithmetic."""

import math
import unittest

from chemistry.model import CATALOG, pretty
from chemistry.preparation import dilution_ml, molar_mass, weighed_mass

INVALID = (0, -0.0, -1.0, math.nan, math.inf, -math.inf, "1", True, None, 10**400)


class MolarMassTests(unittest.TestCase):
    def test_entire_catalog(self):
        for item in CATALOG.values():
            with self.subTest(formula=item.formula):
                mass = molar_mass(item.formula)
                self.assertTrue(math.isfinite(mass) and mass > 0)
                self.assertEqual(molar_mass(pretty(item.formula)), mass)

    def test_reference_masses(self):
        # Flattened atom counts give independent checks for repeated groups and water.
        for formula, expected in {
            "H2O": 18.015,
            "NaCl": 58.44,
            "H3PO4": 97.994,
            "CH3COOH": 60.052,
            "Ca(OH)2": 74.092,
            "Fe2(SO4)3": 399.858,
            "(CH3)3N": 3 * 12.011 + 9 * 1.008 + 14.007,
            "Cu2CO3(OH)2": 2 * 63.546 + 12.011 + 5 * 15.999 + 2 * 1.008,
            "CuSO4·5H2O": 63.546 + 32.06 + 9 * 15.999 + 10 * 1.008,
            "CuSO4.5H2O": 249.677,
            "CuSO₄⋅5H₂O": 249.677,
            "Na2CO3·H2O": 124.003,
            "Na₂CO₃·10H₂O": 286.138,
            "C12H22O11": 342.297,
            "H9999": 9999 * 1.008,
            "H" * 128: 128 * 1.008,
        }.items():
            with self.subTest(formula=formula):
                self.assertAlmostEqual(molar_mass(formula), expected, places=9)

    def test_reject_partial_or_invalid_formulas(self):
        bad = (
            None,
            1,
            b"H2O",
            "",
            "H" * 129,
            " H2O",
            "Na Cl",
            "NаCl",
            "H2O\n",
            "h2o",
            "Xx",
            "H2O!",
            "H2#O",
            "Na+",
            "Cl-",
            "H2O\0",
            "Co\tC",
            "0",
            "2H2O",
            "Na0",
            "H02",
            "H10000",
            "H١",
            "Hᵢ",
            "H.5",
            "C(2H)",
            "O()",
            ")(",
            "K)",
            "(H",
            "((H)2)",
            "K(OH)0",
            "(OH)02",
            "H(OH))",
            "·5H2O",
            "NaCl·",
            "NaCl·2",
            "NaCl·0H2O",
            "NaCl·1.5H2O",
            "NaCl·5H2O·2H2O",
            "NaCl·H2O+",
            "NaCl·10000H2O",
            "NaCl·2SO4",
        )
        for formula in bad:
            with self.subTest(formula=formula), self.assertRaises(ValueError):
                molar_mass(formula)


class PreparationTests(unittest.TestCase):
    def test_mass_volume_units_and_purity(self):
        self.assertAlmostEqual(weighed_mass("NaCl", 0.1, 250), 1.461)
        self.assertAlmostEqual(weighed_mass("NaCl", 0.1, 250, 97.4), 1.5)
        self.assertAlmostEqual(weighed_mass("CuSO₄·5H₂O", 0.01, 100), 0.249677)
        self.assertAlmostEqual(weighed_mass("NaCl", 20, 1_000_000, 100), 1_168_800)
        with self.assertRaises(ValueError):
            weighed_mass("H2O?", 0.1, 250)

    def test_dilution(self):
        self.assertEqual(dilution_ml(2, 0.2, 250), 25)
        self.assertEqual(dilution_ml(20, 20, 1_000_000), 1_000_000)
        self.assertEqual(dilution_ml(1e-300, 1e-300, 1e-100), 1e-100)
        with self.assertRaises(ValueError):
            dilution_ml(1, 1.00001, 250)

    def test_invalid_inputs(self):
        for function, args, index, limit in (
            (weighed_mass, ["NaCl", 1, 100, 98], 1, 20),
            (weighed_mass, ["NaCl", 1, 100, 98], 2, 1_000_000),
            (weighed_mass, ["NaCl", 1, 100, 98], 3, 100),
            (dilution_ml, [1, 0.1, 100], 0, 20),
            (dilution_ml, [20, 0.1, 100], 1, 20),
            (dilution_ml, [1, 0.1, 100], 2, 1_000_000),
        ):
            for value in (*INVALID, math.nextafter(limit, math.inf)):
                args[index] = value
                with (
                    self.subTest(fn=function.__name__, index=index, value=value),
                    self.assertRaises(ValueError),
                ):
                    function(*args)

    def test_reject_nonrepresentable_results(self):
        with self.assertRaises(ValueError):
            weighed_mass("NaCl", 20, 1_000_000, 1e-320)
        with self.assertRaises(ValueError):
            dilution_ml(20, 1e-320, 1e-9)
