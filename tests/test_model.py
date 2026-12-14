"""Offline regression tests. No GTK, network or display required."""

import itertools
import math
import unittest
from dataclasses import replace
from urllib.parse import urlsplit

from chemistry.model import (
    ALIASES,
    BANDS,
    CATALOG,
    CONCENTRATIONS,
    INITIAL,
    SOLUBILITY,
    Criteria,
    concentration_label,
    normalized,
    num,
    ph,
    pretty,
    search,
    select,
)
from chemistry.reagents import REAGENTS
from chemistry.salts import SALTS


def keys(items):
    return {item.key for item in items}


class CatalogTests(unittest.TestCase):
    def test_identity_and_sources(self):
        items = (*REAGENTS, *SALTS)
        self.assertEqual(len(items), len(CATALOG))
        self.assertEqual(len(items), len({normalized(r.formula) for r in items}))
        self.assertEqual(len(items), len({r.name for r in items}))
        self.assertFalse(ALIASES.keys() - CATALOG.keys())
        for item in items:
            with self.subTest(key=item.key):
                self.assertIs(CATALOG[item.key], item)
                self.assertRegex(item.key, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertTrue(item.name.strip() and item.note.strip())
                self.assertRegex(item.formula, r"^\(?[A-Z][A-Za-z0-9()·]*$")
                self.assertEqual(item.formula.count("("), item.formula.count(")"))
                source = urlsplit(item.source)
                self.assertEqual(source.scheme, "https")
                self.assertTrue(source.hostname)
                self.assertIsNone(source.username)

    def test_equilibrium_data(self):
        for r in REAGENTS:
            with self.subTest(key=r.key):
                self.assertIn(r.kind, BANDS)
                self.assertGreater(r.count, 0)
                self.assertEqual(r.strong, r.pk is None)
                if r.kind == "base" and r.strong:
                    self.assertEqual(r.steps, ())
                    self.assertTrue(r.formula.endswith("OH" if r.count == 1 else f"(OH){r.count}"))
                else:
                    self.assertEqual(len(r.steps), r.count - 1)
                stages = r.steps if r.strong else (r.pk, *r.steps)
                self.assertTrue(all(math.isfinite(x) for x in stages))
                self.assertTrue(all(a < b for a, b in itertools.pairwise(stages)))

    def test_salt_observations(self):
        self.assertEqual({s.solubility for s in SALTS}, set(SOLUBILITY))
        for s in SALTS:
            with self.subTest(key=s.key):
                self.assertTrue(s.solid)
                self.assertEqual(s.heated is not None, bool(s.heat_note))
                self.assertEqual(s.solution is None, s.solubility == "insoluble")


class PhTests(unittest.TestCase):
    def test_complete_dissociation_including_water(self):
        # x - Kw/x = z*c, with x equal to [H+] or [OH-].
        for key, z, base in (
            ("hydrochloric", 1, False),
            ("sodium-hydroxide", 1, True),
            ("calcium-hydroxide", 2, True),
        ):
            for c in (1, 0.001, 1e-7, 1e-12):
                with self.subTest(key=key, molarity=c):
                    x = (z * c + math.sqrt((z * c) ** 2 + 4e-14)) / 2
                    expected = 14 + math.log10(x) if base else -math.log10(x)
                    self.assertAlmostEqual(ph(CATALOG[key], c), expected, places=11)

    def test_weak_monoprotic_inverse_problem(self):
        # Choose an ion concentration x, then reconstruct the formal concentration
        # from K = x*[ionized]/[neutral] without invoking any root finder.
        for key, pk, base in (("acetic", 4.757, False), ("ammonia", 4.75, True)):
            for x in (3e-4, 1.1e-7):
                with self.subTest(key=key, x=x):
                    ionized = x - 1e-14 / x
                    c = ionized * (1 + x / 10 ** (-pk))
                    expected = 14 + math.log10(x) if base else -math.log10(x)
                    self.assertAlmostEqual(ph(CATALOG[key], c), expected, places=11)

    def test_sulfuric_second_stage(self):
        # HSO4- ⇌ H+ + SO4²-. At 0.01 M water changes pH by < 1e-9.
        # Dropping Kw gives h² + (K2 - c)h - 2K2*c = 0.
        c, k = 0.01, 10**-1.99
        h = (c - k + math.sqrt((k - c) ** 2 + 8 * k * c)) / 2
        value = ph(CATALOG["sulfuric"], c)
        self.assertAlmostEqual(value, -math.log10(h), delta=1e-9)
        self.assertTrue(-math.log10(2 * c) < value < -math.log10(c))

    def test_phosphate_charge_balance(self):
        # Verify the computed root via the expanded triprotic balance equation.
        k1, k2, k3 = 10**-2.148, 10**-7.199, 10**-12.35
        for c in CONCENTRATIONS:
            with self.subTest(molarity=c):
                h = 10 ** -ph(CATALOG["phosphoric"], c)
                denominator = h**3 + k1 * h**2 + k1 * k2 * h + k1 * k2 * k3
                numerator = k1 * h**2 + 2 * k1 * k2 * h + 3 * k1 * k2 * k3
                self.assertAlmostEqual((h - 1e-14 / h) / c, numerator / denominator, places=11)

    def test_all_dilutions_approach_neutrality(self):
        for r in REAGENTS:
            with self.subTest(key=r.key):
                values = [ph(r, c) for c in sorted(CONCENTRATIONS, reverse=True)]
                if r.kind == "acid":
                    self.assertTrue(all(0 < a < b < 7 for a, b in itertools.pairwise(values)))
                else:
                    self.assertTrue(all(14 > a > b > 7 for a, b in itertools.pairwise(values)))

    def test_invalid_input(self):
        for c in (0, -0.01, 1.01, math.inf, -math.inf, math.nan):
            with self.subTest(molarity=c), self.assertRaises(ValueError):
                ph(CATALOG["acetic"], c)
        for incomplete in (replace(CATALOG["phosphoric"], steps=()), replace(CATALOG["ammonia"], pk=None)):
            with self.subTest(key=incomplete.key), self.assertRaises(ValueError):
                ph(incomplete, 1e-3)


class FilterTests(unittest.TestCase):
    def test_unfiltered_sections(self):
        for section in ("acid", "base"):
            self.assertEqual(select(section, Criteria()), [r for r in REAGENTS if r.kind == section])
        for section in ("color", "sol"):
            self.assertEqual(select(section, Criteria()), list(SALTS))
        self.assertEqual(select("heat", Criteria()), [s for s in SALTS if s.heated])
        with self.assertRaises(ValueError):
            select("unknown", Criteria())

    def test_reference_example_is_ambiguous(self):
        self.assertEqual(keys(select("acid", INITIAL["acid"])), {"phosphoric", "citric"})
        self.assertEqual(select("acid", Criteria(3, True)), [])
        self.assertEqual(select("acid", Criteria(3, False, (4, 6), 0.01)), [])
        self.assertEqual(keys(select("acid", Criteria(2, True))), {"sulfuric"})
        self.assertIn("ammonia", keys(select("base", INITIAL["base"])))
        self.assertNotIn("sodium-hydroxide", keys(select("base", INITIAL["base"])))

    def test_ph_bands_include_both_displayed_endpoints(self):
        # The unrounded value is slightly below 4.00 because of Kw.
        for band in ((2, 4), (4, 6)):
            selection = select("acid", Criteria(band=band, concentration=1e-4))
            self.assertIn("hydrochloric", keys(selection))

    def test_colours_and_solubility(self):
        blue = Criteria(solid="синий", solution="голубой")
        self.assertEqual(keys(select("color", blue)), {"copper-sulfate-pentahydrate"})
        clear = keys(select("color", Criteria(solution="бесцветный")))
        unknown = keys(select("color", Criteria(solution="—")))
        self.assertIn("sodium-chloride", clear)
        self.assertIn("silver-chloride", unknown)
        self.assertTrue(clear.isdisjoint(unknown))
        for category in SOLUBILITY:
            actual = select("sol", Criteria(solubility=category, solid="белый"))
            self.assertTrue(actual)
            self.assertEqual(actual, [s for s in SALTS if s.solubility == category and s.solid == "белый"])

    def test_unlisted_heat_effect_is_not_unchanged(self):
        same = keys(select("heat", Criteria(changed=False)))
        changed = keys(select("heat", Criteria(changed=True)))
        self.assertTrue(same.isdisjoint(changed))
        self.assertEqual(same | changed, keys(select("heat", Criteria())))
        self.assertIn("sodium-bicarbonate", same)
        self.assertNotIn("sodium-chloride", same)
        self.assertIn("malachite", changed)
        black = Criteria(heated="чёрный", solid="зелёный", changed=True)
        self.assertEqual(keys(select("heat", black)), {"malachite"})


class SearchTests(unittest.TestCase):
    def test_normalization_and_typesetting(self):
        self.assertEqual(pretty("CuSO4·5H2O"), "CuSO₄·5H₂O")
        self.assertEqual(pretty("Cu2CO3(OH)2"), "Cu₂CO₃(OH)₂")
        self.assertEqual(pretty("C12H22O11"), "C₁₂H₂₂O₁₁")
        self.assertEqual(normalized(" СВЕТЛО–ЗЕЛЁНЫЙ "), "светлозеленый")
        self.assertEqual(num(3.1256), "3,13")
        self.assertEqual(concentration_label(1e-5), "10⁻⁵ моль/л")

    def test_every_name_and_formula_finds_its_own_card_first(self):
        for item in CATALOG.values():
            for query in (item.name, item.formula, pretty(item.formula)):
                with self.subTest(query=query):
                    self.assertEqual(search(query)[0], item)

    def test_alternate_queries(self):
        for query, key in (
            ("гашеная известь", "calcium-hydroxide"),
            ("марганцовка", "potassium-permanganate"),
            ("фосфорная", "phosphoric"),
            ("сульфат меди (II), пентагидрат", "copper-sulfate-pentahydrate"),
            ("  CuSO₄ * 5H₂O ", "copper-sulfate-pentahydrate"),
            ("feso4.7h2o", "iron-sulfate-heptahydrate"),
        ):
            with self.subTest(query=query):
                self.assertEqual(search(query)[0].key, key)

    def test_empty_unknown_and_restricted_search(self):
        self.assertEqual(keys(search(" ")), set(CATALOG))
        self.assertEqual(search("неизвестное вещество"), [])
        self.assertEqual(search("HCl", SALTS), [])
        self.assertEqual([x.formula for x in search("CuSO4", SALTS)], ["CuSO4", "CuSO4·5H2O"])


if __name__ == "__main__":
    unittest.main()
