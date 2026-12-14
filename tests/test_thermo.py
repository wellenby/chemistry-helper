"""Integration checks for the isolated, fixed-valence IPhreeqc solver."""

import csv
import io
import json
import math
import subprocess
import unittest
from copy import deepcopy
from itertools import pairwise
from unittest.mock import patch

from chemistry.thermo import MAX_PH_STEP, MAX_POINTS, report, solve, validate
from chemistry.worker import calculate


class InputBoundary(unittest.TestCase):
    def test_bad_arguments_are_rejected_before_launch(self):
        valid = ("acetic", 0.01, 25, "sodium-hydroxide", 0.01, 25, 25)
        malformed = (None, True, "0.001", math.nan, math.inf, -math.inf)
        with patch("chemistry.thermo.subprocess.run") as launch:
            checks = {
                0: (None, [], "", "water", "sodium-chloride\nEND", "unknown"),
                1: (*malformed, 0, -1, 1e-8, 0.10001),
                2: (*malformed, 0, -1, 0.00099, 10001),
                6: (*malformed, 4.99, 80.01),
            }
            for index, values in checks.items():
                for offset in (0, 3) if index < 3 else (0,):
                    for value in values:
                        args = list(valid)
                        args[index + offset] = value
                        with self.subTest(args=args), self.assertRaises(ValueError):
                            solve(*args, curve=True)
            for value in (None, 0, "false", [], 1.0):
                with self.subTest(curve=value), self.assertRaises(ValueError):
                    solve(*valid, curve=value)
            launch.assert_not_called()
        for t in (5, 80):
            validate("water", 0, 10000, "acetic", 1e-7, 0.001, t)
            validate("ammonia", 0.1, 0.001, "water", 0, 10000, t)

    def test_no_result_on_worker_failure(self):
        args = ("acetic", 0.01, 25, "water", 0, 25, 25)
        with patch("chemistry.thermo.subprocess.run") as launch:
            for status, data in ((2, b""), (1, b""), (0, b"not-json"), (0, b"[{},[]]")):
                launch.return_value = subprocess.CompletedProcess([], status, stdout=data)
                with self.subTest(status=status, data=data), self.assertRaises(ArithmeticError):
                    solve(*args, curve=True)
            launch.side_effect = subprocess.TimeoutExpired("worker.py", 9)
            with self.assertRaises(ArithmeticError):
                solve(*args)

    def test_bad_reply_cannot_reach_ui_or_export(self):
        args = ("acetic", 0.01, 25, "water", 0, 25, 25)
        result, points = solve(*args)
        with patch("chemistry.thermo.subprocess.run") as launch:
            for path, invalid in (
                ((0, "ph"), math.nan),
                ((0, "total_ml"), 51),
                ((0, "temp"), 30),
                ((0, "water_kg"), 0),
                ((0, "phases"), {"unknown": 1}),
                ((0, "species"), {"H+": -1}),
                ((0, "species"), {"=1+1": 0.1}),
                ((0, "feed"), []),
                ((0, "feed", 0, "totals"), {}),
                ((0, "feed", 1, "supersaturated"), ["unknown"]),
                ((0, "curve_ok"), False),
                ((1,), []),
                ((1, 0), []),
                ((1, 1), [0, 7]),
                ((1, 2), [2, math.inf]),
            ):
                reply = deepcopy([vars(result), points])
                obj = reply
                for key in path[:-1]:
                    obj = obj[key]
                obj[path[-1]] = invalid
                launch.return_value = subprocess.CompletedProcess([], 0, json.dumps(reply).encode())
                with self.subTest(path=path), self.assertRaises(ArithmeticError):
                    solve(*args)

    def test_unresolved_jump_never_marked_as_complete(self):
        class DiscontinuousEngine:
            def evaluate(self, totals, temp, phases, detailed=False):
                if detailed:
                    return {"ph": 13, "residual": 0.0, "water_kg": 1.0, "phases": {}}
                return 13 if totals["Na"] else 7

        args = ("water", 0, 25, "sodium-hydroxide", 0.1, 25, 25)
        result, points = calculate(DiscontinuousEngine(), args, True)
        self.assertFalse(result["curve_ok"])
        self.assertEqual(points, [])


class NativeEquilibrium(unittest.TestCase):
    def run_curve(self, *args):
        result, points = solve(*args, curve=True)
        self.assertEqual(result.temp, args[6])
        self.assertAlmostEqual(result.total_ml, args[2] + args[5])
        self.assertGreater(result.water_kg, 0)
        self.assertLess(abs(result.residual), 1e-10)
        self.assertTrue(result.curve_ok)
        self.assertGreater(len(points), 2)
        self.assertEqual(points[0][0], 0)
        self.assertAlmostEqual(points[-1][0], min(10000.0, args[5] * 2))
        self.assertAlmostEqual(dict(points)[args[5]], result.ph, delta=1e-9)
        self.assertTrue(all(x < y for (x, _), (y, _) in pairwise(points)))
        self.assertTrue(all(abs(p - q) <= MAX_PH_STEP for (_, p), (_, q) in pairwise(points)))
        self.assertLessEqual(len(points), MAX_POINTS)
        self.assertTrue(all(math.isfinite(v) for point in points for v in point))
        for values in (result.species, result.totals, result.phases):
            self.assertTrue(all(math.isfinite(v) and v >= 0 for v in values.values()))
        return result, points

    def test_fractional_and_extreme_volumes(self):
        _, points = self.run_curve("water", 0, 1, "water", 0, 0.1, 25)
        self.assertEqual(len(points), 49)
        self.assertEqual(points[24][0], 0.1)
        self.assertEqual(points[-1][0], 0.2)
        self.run_curve("water", 0, 0.001, "sodium-hydroxide", 0.1, 10000, 25)

    def test_difficult_ferric_mixture_preserves_mass_balance(self):
        args = ("iron-iii-sulfate", 0.1, 25, "sodium-carbonate-decahydrate", 0.1, 25, 80)
        result, _ = solve(*args, curve=False)
        self.assertAlmostEqual(
            result.totals["Fe(3)"] * result.water_kg + result.solids["Ferrihydrite"], 0.005, delta=1e-10
        )
        self.assertAlmostEqual(result.totals["C(4)"] * result.water_kg + result.gas, 0.0025, delta=1e-10)

    def test_pure_water_temperature_model(self):
        for temp in (5, 25, 55, 80):
            with self.subTest(temp=temp):
                water, points = self.run_curve("water", 0, 25, "water", 0, 25, temp)
                # Independent van 't Hoff estimate from this database's 25 °C pKw
                # and delta H. The tolerance accounts for rounded gas constants.
                dp = 55810 / (8.3144626 * math.log(10)) * (1 / (273.15 + temp) - 1 / 298.15)
                self.assertAlmostEqual(water.ph + water.poh, 13.997 + dp, delta=6e-5)
                self.assertAlmostEqual(water.ph, water.poh, delta=1e-6)
                self.assertAlmostEqual(water.species["H+"], water.species["OH-"], delta=1e-14)
                self.assertTrue(all(abs(p - water.ph) < 1e-8 for _, p in points))
                self.assertFalse(water.phases)
                self.assertFalse(water.totals)

    def test_strong_neutralization_and_buffer(self):
        acid = ("hydrochloric", 0.01, 25)
        base = ("sodium-hydroxide", 0.01, 25)
        strong, curve = self.run_curve(*acid, *base, 25)
        self.assertAlmostEqual(strong.ph, strong.poh, delta=0.002)
        self.assertLess(curve[0][1], 2.1)
        self.assertGreater(curve[-1][1], 11)
        self.assertTrue(all(y <= v for (_, y), (_, v) in pairwise(curve)))
        self.assertAlmostEqual(strong.totals["Cl"], 0.005, delta=1e-8)
        self.assertAlmostEqual(strong.totals["Na"], 0.005, delta=1e-8)
        weak, points = self.run_curve("acetic", 0.01, 25, *base, 25)
        self.assertTrue(8 < weak.ph < 8.4)
        self.assertAlmostEqual(dict(points)[12.5], 4.76, delta=0.08)
        acetate = sum(v for k, v in weak.species.items() if "Acetate" in k)
        self.assertAlmostEqual(acetate * weak.water_kg, 0.00025, delta=1e-11)
        self.assertFalse(weak.phases)

    def test_solid_mass_balances(self):
        cases = (
            ("silver-nitrate", "sodium-chloride", 0.01, "Cerargyrite", ("Ag", "Cl")),
            ("barium-chloride", "sodium-sulfate", 0.01, "Barite", ("Ba", "S(6)")),
            ("copper-sulfate-pentahydrate", "sodium-hydroxide", 0.02, "Cu(OH)2", ("Cu(2)",)),
            ("iron-iii-chloride", "sodium-hydroxide", 0.03, "Ferrihydrite", ("Fe(3)",)),
            ("sodium-carbonate", "calcium-chloride", 0.01, "Calcite", ("C(4)", "Ca")),
        )
        for first, second, cb, phase, conserved in cases:
            with self.subTest(phase=phase):
                r, _ = self.run_curve(first, 0.01, 25, second, cb, 25, 25)
                self.assertEqual(set(r.solids), {phase})
                self.assertIn(phase, r.candidates)
                self.assertEqual(r.gas, 0)
                self.assertTrue(0.0002 < r.solids[phase] <= 0.00025)
                for k in conserved:
                    aqueous = r.totals[k] * r.water_kg
                    self.assertAlmostEqual(aqueous + r.solids[phase], 0.00025, delta=1e-11)

    def test_co2_partition_and_batch_scaling(self):
        for scale in (1, 4):
            with self.subTest(scale=scale):
                r, _ = self.run_curve(
                    "sodium-bicarbonate", 0.1, 25 * scale, "hydrochloric", 0.1, 25 * scale, 25
                )
                self.assertEqual(r.solids, {})
                self.assertTrue(0 < r.gas < 0.0025 * scale)
                self.assertAlmostEqual(r.totals["C(4)"] * r.water_kg + r.gas, 0.0025 * scale, delta=1e-10)
                if scale == 1:
                    initial = r
                else:
                    self.assertAlmostEqual(r.gas, initial.gas * scale, delta=1e-10)
                    self.assertAlmostEqual(r.ph, initial.ph, delta=1e-9)

    def test_separate_oxidation_states_and_input_order(self):
        left = ("iron-chloride", 0.01, 15)
        right = ("potassium-nitrate", 0.02, 30)
        r, _ = self.run_curve(*left, *right, 55)
        reverse, curve = solve(*right, *left, 55, curve=False)
        self.assertEqual(curve, [])
        self.assertFalse(reverse.curve_ok)
        self.assertAlmostEqual(r.ph, reverse.ph, delta=1e-8)
        self.assertEqual(set(r.totals), {"Fe(2)", "Cl", "N(5)", "K"})
        self.assertIn("Fe+2", r.species)
        self.assertNotIn("NH4+", r.species)
        self.assertNotIn("Fe+3", r.species)
        self.assertAlmostEqual(r.totals["Fe(2)"] * r.water_kg, 0.00015, delta=1e-10)
        self.assertAlmostEqual(r.totals["N(5)"] * r.water_kg, 0.0006, delta=1e-10)
        a, _ = self.run_curve("ammonia", 0.01, 25, "hydrochloric", 0.01, 25, 25)
        self.assertIn("NH4+", a.species)
        self.assertNotIn("NO3-", a.species)
        self.assertTrue(5.5 < a.ph < 6.1)

    def test_feed_checked_before_precipitation(self):
        args = ("calcium-hydroxide", 0.1, 25, "water", 0, 25, 25)
        mixture, points = solve(*args, curve=False)
        self.assertIn("Portlandite", mixture.feed[0]["supersaturated"])
        self.assertGreater(mixture.solids["Portlandite"], 0)
        self.assertIn("supersaturated,Portlandite", report(args, mixture, points))

    def test_csv_units_and_curve_roundtrip(self):
        args = ("silver-nitrate", 0.01, 25, "sodium-chloride", 0.01, 25, 25)
        r, points = self.run_curve(*args)
        rows = list(csv.reader(io.StringIO(report(args, r, points))))
        self.assertEqual(rows[0], ["quantity", "component", "value", "unit"])
        self.assertTrue(all(len(row) == 4 for row in rows))
        self.assertIn(["A", "silver-nitrate", "AgNO3", ""], rows)
        self.assertIn(["B", "sodium-chloride", "NaCl", ""], rows)
        fields = {
            (group, name): (float(value), unit)
            for group, name, value, unit in rows
            if group in {"mixture", "species", "solid", "dissolved_total"}
        }
        self.assertEqual(fields["mixture", "pH"], (r.ph, ""))
        self.assertEqual(fields["mixture", "temperature"], (25, "degC"))
        self.assertEqual(fields["mixture", "volume"], (50, "mL"))
        self.assertEqual(fields["solid", "Cerargyrite"], (r.solids["Cerargyrite"], "mol"))
        self.assertEqual(fields["species", "Ag+"], (r.species["Ag+"], "mol/kgw"))
        self.assertEqual(fields["dissolved_total", "Ag"], (r.totals["Ag"], "mol/kgw"))
        self.assertEqual([(float(x), float(y)) for k, x, y, _ in rows if k == "point"], points)


if __name__ == "__main__":
    unittest.main()
