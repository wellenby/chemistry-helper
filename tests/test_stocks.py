"""Integrity checks for the analytical stock catalog. No chemistry engine required."""

import re
import unittest
from collections import Counter

from chemistry.model import CATALOG
from chemistry.preparation import molar_mass
from chemistry.stocks import STOCK_MAP

# A representative species and its formal charge for each conserved component.
# The expanded atom balance below is independent of the catalog's salt builder.
BASIS = {
    "Ag": ("Ag", 1),
    "Al": ("Al", 3),
    "B": ("H3BO3", 0),
    "Ba": ("Ba", 2),
    "Br": ("Br", -1),
    "C(4)": ("CO3", -2),
    "Ca": ("Ca", 2),
    "Cl": ("Cl", -1),
    "Co(2)": ("Co", 2),
    "Cu(2)": ("Cu", 2),
    "Fe(2)": ("Fe", 2),
    "Fe(3)": ("Fe", 3),
    "I": ("I", -1),
    "K": ("K", 1),
    "Li": ("Li", 1),
    "Mg": ("Mg", 2),
    "Mn(2)": ("Mn", 2),
    "N(-3)": ("NH4", 1),
    "N(5)": ("NO3", -1),
    "Na": ("Na", 1),
    "Ni": ("Ni", 2),
    "P": ("PO4", -3),
    "S(6)": ("SO4", -2),
    "Sr": ("Sr", 2),
    "Zn": ("Zn", 2),
    "Acetate": ("C2H3O2", -1),
    "Benzoate": ("C7H5O2", -1),
    "Butylamine": ("C4H11N", 0),
    "Butyrate": ("C4H7O2", -1),
    "Citrate": ("C6H5O7", -3),
    "Diethylamine": ("C4H11N", 0),
    "Dimethylamine": ("C2H7N", 0),
    "Edta": ("C10H12N2O8", -4),
    "Ethylenediamine": ("C2H8N2", 0),
    "Formate": ("CHO2", -1),
    "Glutamate": ("C5H7NO4", -2),
    "Glycine": ("C2H4NO2", -1),
    "Isobutyrate": ("C4H7O2", -1),
    "Isopropylamine": ("C3H9N", 0),
    "Isovalerate": ("C5H9O2", -1),
    "Methylamine": ("CH5N", 0),
    "Phthalate": ("C8H4O4", -2),
    "Propionate": ("C3H5O2", -1),
    "Propylamine": ("C3H9N", 0),
    "Salicylate": ("C7H4O3", -2),
    "Tartarate": ("C4H4O6", -2),
    "Trimethylamine": ("C3H9N", 0),
    "Valerate": ("C5H9O2", -1),
}


def atoms(formula):
    """Expand a neutral formula, including grouped ions and crystal water."""
    core, dot, hydrate = formula.partition("·")
    if dot:
        multiplier = int(hydrate.removesuffix("H2O") or 1)
        core += "H2O" * multiplier
    expanded = re.sub(r"\(([^()]+)\)([0-9]+)", lambda m: m[1] * int(m[2]), core)
    counts = Counter()
    for symbol, n in re.findall(r"([A-Z][a-z]?)([0-9]*)", expanded):
        counts[symbol] += int(n or 1)
    return counts


class StockTests(unittest.TestCase):
    def test_identity_and_display(self):
        self.assertGreaterEqual(len(STOCK_MAP), 200)
        for field in ("formula", "ru", "en"):
            self.assertEqual(len(STOCK_MAP), len({getattr(s, field) for s in STOCK_MAP.values()}))
        for key, stock in STOCK_MAP.items():
            with self.subTest(key=key):
                self.assertEqual(stock.key, key)
                self.assertRegex(key, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertIn(stock.kind, {"acid", "base", "salt", "other"})
                self.assertRegex(stock.ru, r"[А-Яа-яЁё]")
                self.assertTrue(stock.en.isascii())
                self.assertRegex(stock.formula, r"^[a-zA-Z0-9()]+(?:·[0-9]*H2O)?$")
                self.assertGreater(molar_mass(stock.formula), 0)
                self.assertEqual(not stock.components, key == "water")
                self.assertTrue(all(type(v) is int and v > 0 for v in stock.components.values()))

    def test_balanced_expanded_formulas(self):
        for key, stock in STOCK_MAP.items():
            with self.subTest(key=key):
                difference = atoms(stock.formula)
                for component, count in stock.components.items():
                    basis, charge = BASIS[component]
                    difference.subtract({k: n * count for k, n in atoms(basis).items()})
                    # Neutralize the representative charge with protons. The only
                    # remaining difference must be a whole number of water molecules.
                    difference["H"] += count * charge
                oxygen = difference.pop("O", 0)
                self.assertEqual(difference.pop("H", 0), 2 * oxygen)
                self.assertFalse(any(difference.values()), difference)

    def test_legacy_keys_and_required_compounds(self):
        formulas = {s.formula: key for key, s in STOCK_MAP.items()}
        for key, item in CATALOG.items():
            if item.formula in formulas or key in STOCK_MAP:
                self.assertEqual(formulas[item.formula], key)
        legacy = {
            "water",
            "hydrochloric",
            "nitric",
            "acetic",
            "ammonia",
            "citric",
            "phosphoric",
            "sodium-hydroxide",
            "potassium-hydroxide",
            "sodium-chloride",
            "potassium-chloride",
        }
        self.assertTrue(legacy <= STOCK_MAP.keys())
        required = {
            "AgNO3": {"Ag": 1, "N(5)": 1},
            "BaCl2": {"Ba": 1, "Cl": 2},
            "FeCl3": {"Fe(3)": 1, "Cl": 3},
            "FeSO4·7H2O": {"Fe(2)": 1, "S(6)": 1},
            "CuSO4·5H2O": {"Cu(2)": 1, "S(6)": 1},
            "NiCl2": {"Ni": 1, "Cl": 2},
            "CoCl2·6H2O": {"Co(2)": 1, "Cl": 2},
            "NaHCO3": {"Na": 1, "C(4)": 1},
            "Na2HPO4": {"Na": 2, "P": 1},
            "NH3": {"N(-3)": 1},
            "C6H8O7": {"Citrate": 1},
            "CH3COOH": {"Acetate": 1},
            "C4H6O6": {"Tartarate": 1},
            "C6H4(COOH)2": {"Phthalate": 1},
        }
        for formula, expected in required.items():
            self.assertEqual(STOCK_MAP[formulas[formula]].components, expected)

    def test_hydrates_preserve_analytical_composition(self):
        lookup = {s.formula: s for s in STOCK_MAP.values()}
        for formula, stock in lookup.items():
            base, dot, water = formula.partition("·")
            if dot and base in lookup:
                with self.subTest(formula=formula):
                    self.assertEqual(stock.components, lookup[base].components)
                    self.assertEqual(stock.kind, lookup[base].kind)
                    n = int(water[:-3] or 1)
                    self.assertAlmostEqual(
                        molar_mass(formula) - molar_mass(base), n * molar_mass("H2O"), places=10
                    )


if __name__ == "__main__":
    unittest.main()
