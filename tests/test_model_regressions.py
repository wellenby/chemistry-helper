"""Numerical input, refinement and export regression tests without GTK."""

import csv
import io
import itertools
import math
import unittest
from dataclasses import replace

from chemistry.mixing import mix, parse_number, report, series
from chemistry.model import CATALOG, ph


class InputTests(unittest.TestCase):
    def test_numeric_entry_length_and_type(self):
        self.assertEqual(parse_number(" " * 31 + "1"), 1)
        for value in (None, True, 1, b"1", [], " " * 32 + "1", "1" + " " * 32):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_number(value)

    def test_no_rounding_onto_permitted_boundaries(self):
        for value in ("1.00000000000000000001", "20,00000000000000001", "0.100000000000000001"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_number(value)
        for value in ("1.00000000000000000000", "100,0e-2", "+.1E1"):
            self.assertEqual(parse_number(value), 1.0)
        for value in (1e-300, 0.1, math.nextafter(1.0, math.inf), 1e300):
            self.assertEqual(parse_number(str(value)), value)

    def test_invalid_concentration_even_after_cache_hit(self):
        reagent = CATALOG["acetic"]
        self.assertTrue(math.isfinite(ph(reagent, 1.0)))
        for value in (True, None, "1", [], 10**400):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ph(reagent, value)

    def test_missing_second_stage_is_not_complete_dissociation(self):
        sulfuric = CATALOG["sulfuric"]
        for reagent in (replace(sulfuric, steps=()), replace(sulfuric, steps=(math.nan,))):
            with self.subTest(reagent=reagent), self.assertRaises(ValueError):
                ph(reagent, 0.01)


class CurveTests(unittest.TestCase):
    def test_steep_transition_at_extreme_volume_ratio(self):
        args = ("hydrochloric", 0.1, 0.001, "sodium-hydroxide", 0.1, 10_000)
        for corrected in (False, True):
            with self.subTest(davies=corrected):
                points = series(*args, davies=corrected)
                self.assertEqual(dict(points)[0.001], 7.0)
                self.assertEqual(points[-1][0], 10_000)
                for (x, p), (y, q) in itertools.pairwise(points):
                    self.assertLess(x, y)
                    self.assertLessEqual(abs(p - q), 0.12)

    def test_export_preserves_exact_dose_and_points(self):
        # 0.014 * 40 / 80 rounds to a different float than the dose 0.007.
        args = ("sodium-chloride", 0.01, 0.1, "acetic", 0.1, 0.007)
        result = mix(*args)
        points = series(*args)
        self.assertEqual(points[-1][0], 2 * args[-1])
        self.assertEqual(sum(math.isclose(x, args[-1]) for x, _ in points), 1)
        rows = list(csv.DictReader(io.StringIO(report(args, result, points))))
        curve = [(float(r["volume_B_mL"]), float(r["value"])) for r in rows if r["section"] == "curve"]
        self.assertEqual(curve, points)
        exported = next(r["value"] for r in rows if r["quantity"] == "pH" and r["section"] == "result")
        self.assertEqual(float(exported), dict(curve)[args[-1]])
