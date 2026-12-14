"""Qualitative appearance and consistency, without a display or native library."""

import itertools
import math
import unittest
from dataclasses import FrozenInstanceError

from chemistry.optics import tone
from chemistry.stocks import STOCK_MAP


class ToneTests(unittest.TestCase):
    def test_water_and_colorless_stocks(self):
        clear = tone({}, {})
        self.assertEqual((clear.hex, clear.ru, clear.en), ("e0effa", "Бесцветный", "Colorless"))
        self.assertFalse(clear.uncertain)
        metals = {"Cu(2)", "Fe(2)", "Fe(3)", "Co(2)", "Mn(2)", "Ni"}
        for stock in STOCK_MAP.values():
            if metals.isdisjoint(stock.components):
                with self.subTest(stock=stock.key):
                    self.assertEqual(tone(stock.components, {}), clear)

    def test_aqua_ions_and_aliases(self):
        for metal, ion, label in (
            ("Cu(2)", "Cu++", "Blue"),
            ("Fe(2)", "Fe++", "Pale green"),
            ("Fe(3)", "Fe+++", "Pale violet"),
            ("Ni", "Ni++", "Green"),
            ("Co(2)", "Co++", "Pink"),
            ("Mn(2)", "Mn++", "Pale pink"),
        ):
            with self.subTest(metal=metal):
                amounts = {metal: 0.04}
                result = tone(amounts, {ion: 0.04})
                canonical = ion.rstrip("+") + "+" + str(ion.count("+"))
                self.assertEqual(result, tone(amounts, {canonical: 0.04}))
                self.assertEqual(result.en, label)
                self.assertFalse(result.uncertain)
                self.assertRegex(result.hex, r"^[0-9a-f]{6}$")
                self.assertRegex(result.ru, r"^[А-Я]")
                self.assertNotEqual(result.hex, "e0effa")

    def test_gradient_and_trace_after_precipitation(self):
        base = bytes.fromhex("e0effa")
        levels = (0, 5.7e-7, 0.0001, 0.001, 0.01, 0.1, 1)
        shades = [tone({"Cu(2)": v}, {"Cu+2": v}) for v in levels]
        self.assertEqual(shades[0], shades[1])
        distances = [math.dist(bytes.fromhex(t.hex), base) for t in shades[1:]]
        self.assertTrue(all(b > a for a, b in itertools.pairwise(distances)))
        # No copper dissolved: even a stale species value cannot add copper.
        self.assertEqual(tone({"Cu(2)": 0}, {"Cu+2": 1}), tone({}, {}))

    def test_sulfate_pairs_do_not_double_count(self):
        totals = {"Cu(2)": 0.025, "S(6)": 0.025}
        pairs = {"Cu+2": 0.015, "CuSO4": 0.010, "SO4-2": 0.015}
        self.assertEqual(tone(totals, pairs), tone(totals, {"Cu+2": 0.025}))

    def test_hydrolysis_dimers_and_valence(self):
        ferric = {"Fe(3)": 0.01}
        dimer = tone(ferric, {"Fe2(OH)2+4": 0.005})
        self.assertEqual(dimer.en, "Yellow")
        self.assertEqual(dimer, tone(ferric, {"FeOH++": 0.01}))
        self.assertEqual(dimer, tone(ferric, {"Fe3(OH)4+5": 0.01 / 3}))
        self.assertNotEqual(dimer.hex, tone(ferric, {"Fe+3": 0.01}).hex)
        self.assertNotEqual(dimer.hex, tone({"Fe(2)": 0.01}, {"Fe+2": 0.01}).hex)

    def test_reported_ligands(self):
        for metal, ion, color in (
            ("Fe(3)", "Fe(Salicylate)+", "Violet"),
            ("Ni", "Ni(Ethylenediamine)+2", "Blue-green"),
            ("Ni", "Ni(Ethylenediamine)2++", "Deep blue"),
            ("Ni", "Ni(Ethylenediamine)3+2", "Violet"),
            ("Ni", "Ni(Edta)--", "Deep blue"),
            ("Cu(2)", "Cu(Edta)-2", "Deep blue"),
            ("Cu(2)", "CuCl4--", "Yellow-green"),
        ):
            with self.subTest(ion=ion):
                self.assertEqual(tone({metal: 0.01}, {ion: 0.01}).en, color)

    def test_ammine_series_missing_from_minteq(self):
        totals = {"Cu(2)": 0.01, "N(-3)": 0.1}
        self.assertEqual(tone(totals, {"Cu+2": 0.01, "NH4+": 0.1}).en, "Blue")
        partial = tone(totals, {"CuNH3+2": 0.01, "NH3": 0.09})
        self.assertTrue(partial.uncertain)
        self.assertEqual(partial.en, "Unknown")
        trace = tone({"Cu(2)": 1e-7}, {"CuNH3+2": 1e-7, "NH3": 0.03})
        self.assertTrue(trace.uncertain)

    def test_mixed_color_order_invariance(self):
        totals = {"Ni": 0.03, "Co(2)": 0.03}
        species = {"Co+2": 0.03, "Ni+2": 0.03}
        mixed = tone(totals, species)
        self.assertTrue(mixed.uncertain)
        self.assertEqual(mixed.en, "Mixed")
        self.assertEqual(mixed, tone(dict(reversed(totals.items())), dict(reversed(species.items()))))
        for key, ion in (("Ni", "Ni+2"), ("Co(2)", "Co+2")):
            self.assertNotEqual(mixed.hex, tone({key: 0.03}, {ion: 0.03}).hex)

    def test_uncertainty_and_inconsistent_data(self):
        totals = {"Cu(2)": 0.01}
        self.assertTrue(tone(totals, {}).uncertain)
        self.assertEqual(tone(totals, {}).en, "Blue")
        self.assertEqual(tone({"NewMetal": 0.01}, {}).en, "Unknown")
        self.assertEqual(tone(totals, {"Cu(Citrate)-": 0.01}).en, "Unknown")
        self.assertEqual(tone(totals, {"Cu+2": 0.02}).en, "Unknown")
        self.assertEqual(tone(totals, {"Cu+2": 0.01, "Cu++": 0.02}).en, "Unknown")
        self.assertTrue(tone(totals, {"Cu+2": 0.009, "Cu(Citrate)-": 0.001}).uncertain)

    def test_bad_values_and_immutability(self):
        for bad in (float("nan"), float("inf"), -0.01, 10**400, True, "0.01", None):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                tone({"Cu(2)": bad}, {})
            with self.subTest(value=bad), self.assertRaises(ValueError):
                tone({}, {"Cl-": bad})
        with self.assertRaises(FrozenInstanceError):
            tone({}, {}).ru = "test"
