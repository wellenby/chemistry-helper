"""Existing local data remains available after changing the application ID."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chemistry import APP_ID
from chemistry.storage import Favorites, Preferences, migrate_legacy


class Migration(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, XDG_DATA_HOME=str(base), XDG_CONFIG_HOME=str(base)))
        self.old = base / "io.github.chemistryhelper.ChemistryHelper"
        self.new = base / APP_ID
        self.old.mkdir()
        self.bookmarks = self.old / "favorites.json"
        self.prefs = self.old / "preferences.json"
        self.prefs.write_text('{"theme":"dark","language":"ru"}')
        self.bookmarks.write_text('["acetic"]')

    def test_import_only_when_missing(self):
        migrate_legacy()
        self.assertEqual(Preferences().theme, "dark")
        fav = Favorites(self.new / "favorites.json")
        self.assertEqual(fav.keys, ["acetic"])
        fav.toggle("nitric")
        Preferences().save("en", "light")
        migrate_legacy()
        self.assertEqual(Favorites(fav.path).keys, ["nitric", "acetic"])
        self.assertEqual(Preferences().theme, "light")
        self.assertEqual(self.bookmarks.read_text(), '["acetic"]')
        self.assertEqual(self.prefs.read_text(), '{"theme":"dark","language":"ru"}')

    def test_links_invalid_data_and_existing_destination(self):
        self.bookmarks.write_text('["../not-a-key"]')
        self.prefs.rename(self.old / "target")
        self.prefs.symlink_to("target")
        migrate_legacy()
        self.assertFalse(self.new.exists())
        self.new.mkdir()
        target = self.new / self.prefs.name
        target.write_text("invalid")
        self.prefs.unlink()
        (self.old / "target").rename(self.prefs)
        self.bookmarks.unlink()
        os.mkfifo(self.bookmarks)
        migrate_legacy()
        self.assertEqual(target.read_text(), "invalid")
        self.assertFalse((self.new / self.bookmarks.name).exists())
