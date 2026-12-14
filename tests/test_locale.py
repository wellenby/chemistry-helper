"""Language coverage and private preference storage."""

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chemistry.i18n import configure, tr
from chemistry.model import CATALOG, num
from chemistry.phases import PHASES
from chemistry.stocks import STOCK_MAP
from chemistry.storage import Preferences


class Text(unittest.TestCase):
    def tearDown(self):
        configure("ru")

    def test_reference_translation(self):
        configure("en")
        for item in CATALOG.values():
            for field in ("name", "note", "solid", "solution", "heated", "heat_note"):
                original = getattr(item, field, None)
                if original:
                    self.assertNotRegex(tr(original), "[а-яА-ЯёЁ]")
        self.assertEqual(num(2.5), "2.50")
        configure("ru")
        self.assertEqual(num(2.5), "2,50")
        with self.assertRaises(ValueError):
            configure("invalid")

    def test_bilingual_names(self):
        for item in [*STOCK_MAP.values(), *PHASES]:
            self.assertRegex(item.ru, "[а-яА-Я]")
            self.assertRegex(item.en, "[a-zA-Z]")
            self.assertIsNone(re.search("[а-яА-ЯёЁ]", item.en))
            self.assertEqual(item.en, item.en.strip())


class Settings(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, LANGUAGE="ru"))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "preferences.json"

    def test_atomic_save(self):
        prefs = Preferences(self.path)
        self.assertEqual((prefs.language, prefs.theme), ("ru", "system"))
        prefs.save("en", "dark")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with patch("chemistry.storage.os.replace", side_effect=OSError), self.assertRaises(OSError):
            prefs.save("ru", "system")
        for stored in (prefs, Preferences(self.path)):
            self.assertEqual((stored.language, stored.theme), ("en", "dark"))
        with self.assertRaises(ValueError):
            prefs.save("en", "../../dark")
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_files_preserved(self):
        for content in ("[]", '{"language":"ru","theme":"bad"}', "null", "x" * 65537):
            self.path.write_text(content)
            prefs = Preferences(self.path)
            self.assertTrue(prefs.error)
            with self.assertRaises(OSError):
                prefs.save("ru", "system")
            self.assertEqual(self.path.read_text(), content)
        self.path.unlink()
        self.path.symlink_to(self.path.parent / "target")
        self.assertTrue(Preferences(self.path).error)
        self.path.unlink()
        os.mkfifo(self.path)
        self.assertTrue(Preferences(self.path).error)
