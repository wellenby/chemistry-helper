"""Cross-feature checks, including invalid data and simulated write failures."""

import csv
import io
import itertools
import math
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chemistry.mixing import (
    STOCKS,
    display_species,
    equivalence_ml,
    mix,
    parse_number,
    relation,
    report,
    series,
)
from chemistry.model import search
from chemistry.preparation import assay
from chemistry.storage import Favorites


class Inputs(unittest.TestCase):
    def test_numeric(self):
        for text, value in [(" 1,25 ", 1.25), (".12", 0.12), ("1e-2", 0.01), ("-3,5E+2", -350)]:
            self.assertEqual(parse_number(text), value)
        for text in [
            "1e999",
            "1e-500",
            "nan",
            "inf",
            "1 000",
            "1,2.3",
            "1/2",
            "0x12",
            "2**4",
            "e5",
            ".",
            "",
            "-,e1",
            "9" * 100,
            "=1+2",
        ]:
            with self.assertRaises(ValueError):
                parse_number(text)

    def test_titration(self):
        self.assertAlmostEqual(assay(0.02, 12.5, 25, 2, 1), 0.02)
        self.assertAlmostEqual(assay(0.02, 12.5, 25, 1, 2), 0.005)
        for i in range(5):
            for bad in (0, -1, math.nan, math.inf, None, False):
                values = [0.1, 10, 5, 1, 1]
                values[i] = bad
                with self.assertRaises(ValueError):
                    assay(*values)
        with self.assertRaises(ValueError):
            assay(0.1, 10, 5, 1.5, 1)

    def test_synonyms(self):
        found = [i.name.casefold() for i in search("")]
        self.assertEqual(found, sorted(found))
        self.assertEqual(search("английская соль")[0].formula, "MgSO4·7H2O")
        self.assertEqual(search("калийная селитра")[0].formula, "KNO3")


class Results(unittest.TestCase):
    def test_relations(self):
        for a, b in itertools.product(STOCKS, repeat=2):
            self.assertEqual(relation(a, b), relation(b, a))
        self.assertEqual(display_species("HPO4--"), "HPO₄²⁻")
        self.assertEqual(display_species("NH4+"), "NH₄⁺")
        self.assertEqual(equivalence_ml("hydrochloric", 0.01, 50, "potassium-hydroxide", 0.1), 5)
        self.assertIsNone(equivalence_ml("phosphoric", 0.1, 10, "sodium-hydroxide", 0.1))
        self.assertIsNone(equivalence_ml("ammonia", 0.1, 10, "acetic", 0.1))

    def test_plot_and_export(self):
        for corrected in (False, True):
            args = ("acetic", 0.01, 25, "sodium-hydroxide", 0.015, 23.88)
            result = mix(*args, davies=corrected)
            points = series(*args, davies=corrected)
            self.assertEqual(dict(points)[args[-1]], result.ph)
            self.assertEqual(points[0][0], 0)
            self.assertEqual(points[-1][0], 2 * args[-1])
            self.assertTrue(all(x < y and m <= n for (x, m), (y, n) in itertools.pairwise(points)))
            self.assertIn(equivalence_ml(*args[:5]), dict(points))
            rows = list(csv.DictReader(io.StringIO(report(args, result, points))))
            self.assertEqual(rows[0]["quantity"].startswith("davies"), corrected)
            saved = [r for r in rows if r["section"] == "curve"]
            self.assertEqual(len(saved), len(points))
            for row, (x, y) in zip(saved, points, strict=True):
                self.assertAlmostEqual(float(row["value"]), y, places=9)
                self.assertAlmostEqual(float(row["volume_B_mL"]), x, places=9)

    def test_extreme_curve(self):
        args = ("hydrochloric", 0.0001, 0.001, "sodium-hydroxide", 0.08, 10000)
        data = series(*args)
        self.assertEqual(data[-1][0], 10000)
        self.assertTrue(all(0 <= y <= 14 for _, y in data))
        self.assertTrue(any(abs(y - 7) < 1e-9 for _, y in data))


class Storage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "fav.json"

    def test_new_and_reload(self):
        f = Favorites(self.path)
        self.assertTrue(f.toggle("citric"))
        self.assertTrue(f.toggle("acetic"))
        self.assertEqual(Favorites(self.path).keys, ["acetic", "citric"])
        self.assertFalse(f.toggle("citric"))
        self.assertEqual(Favorites(self.path).keys, ["acetic"])
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_failure_leaves_previous_state(self):
        f = Favorites(self.path)
        f.toggle("citric")
        with (
            patch("chemistry.storage.os.replace", side_effect=OSError("disk full")),
            self.assertRaises(OSError),
        ):
            f.toggle("acetic")
        self.assertEqual(f.keys, ["citric"])
        self.assertEqual(Favorites(self.path).keys, f.keys)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_no_overwrites(self):
        for content in [b"{}", b"[null]", b"[", b"[]" + b" " * 65536, b"\xff", b'["\\ud800"]']:
            self.path.write_bytes(content)
            with self.assertRaises(OSError):
                Favorites(self.path).toggle("ammonia")
            self.assertEqual(self.path.read_bytes(), content)
        other = self.path.with_name("other")
        other.symlink_to(self.path)
        self.assertTrue(Favorites(other).error)
        other.unlink()
        os.mkfifo(other)
        self.assertTrue(Favorites(other).error)


if __name__ == "__main__":
    unittest.main()
