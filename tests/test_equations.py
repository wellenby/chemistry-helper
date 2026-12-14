"""Check the displayed equations directly, independently of PHREEQC."""

import re
import unittest
from collections import Counter

from chemistry.equations import phase_equation
from chemistry.phases import PHASES

_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_CHARGE = {"": 0, "⁺": 1, "²⁺": 2, "³⁺": 3, "⁻": -1, "²⁻": -2, "³⁻": -3}


def _balance(side):
    counts = Counter()
    charge = 0
    for term in side.split(" + "):
        parsed = re.fullmatch(r"(?:([2-9]) )?([A-Za-z₀-₉()]+)(?:·([2-9])H₂O)?([²³]?[⁻⁺])?[↓↑*]?", term)
        if not parsed:
            raise ValueError(f"Unrecognized term {term!r}")
        coefficient, core, hydrate, suffix = parsed.groups()
        multiplier = int(coefficient or 1)
        charge += multiplier * _CHARGE[suffix or ""]
        formula = re.sub(r"\(([A-Za-z0-9]+)\)([2-9])", lambda m: m[1] * int(m[2]), core.translate(_DIGITS))
        formula += "H2O" * int(hydrate or 0)
        if not re.fullmatch(r"(?:[A-Z][a-z]?[0-9]*)+", formula):
            raise ValueError(f"Unrecognized formula {formula!r}")
        for atom, count in re.findall(r"([A-Z][a-z]?)([0-9]*)", formula):
            counts[atom] += multiplier * int(count or 1)
    return counts, charge


class EquationTests(unittest.TestCase):
    def test_all_solid_products_and_balances(self):
        for phase in PHASES:
            with self.subTest(name=phase.name):
                line = phase_equation(phase.name)
                left, right = line.split(" ⇌ ")
                self.assertEqual(line.count("↓"), 1)
                self.assertNotIn("↑", line)
                solid = right.split("↓")[0].translate(_DIGITS).replace("·", ":")
                self.assertEqual(solid, phase.formula)
                atoms, charge = _balance(left)
                self.assertEqual(charge, 0)
                self.assertEqual(_balance(right), (atoms, charge))

    def test_gas(self):
        line = phase_equation("CO2(g)")
        self.assertEqual(line, "CO₂* ⇌ CO₂↑")
        left, right = line.split(" ⇌ ")
        self.assertEqual(_balance(left), _balance(right))

    def test_distinct_iron_charges(self):
        self.assertEqual(phase_equation("Fe(OH)2"), "Fe²⁺ + 2 OH⁻ ⇌ Fe(OH)₂↓")
        self.assertEqual(phase_equation("Ferrihydrite"), "Fe³⁺ + 3 OH⁻ ⇌ Fe(OH)₃↓")

    def test_unknown_phase(self):
        with self.assertRaises(KeyError):
            phase_equation("unlisted")
