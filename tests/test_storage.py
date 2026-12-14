"""Regressions for stale windows, invalid state and unsafe paths."""

import fcntl
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from chemistry.model import CATALOG
from chemistry.stocks import STOCK_MAP
from chemistry.storage import Favorites, Preferences


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.home / "state"
        self.path = self.folder / "state.json"

    def test_locale_precedence_and_persistence(self):
        cases = [
            ({}, "en"),
            ({"LANG": "ru_RU.UTF-8"}, "ru"),
            ({"LANG": "ru_RU", "LC_MESSAGES": "C.UTF-8"}, "en"),
            ({"LC_ALL": "ru", "LC_MESSAGES": "en"}, "ru"),
            ({"LANGUAGE": "de:en_GB:ru", "LC_ALL": "ru"}, "en"),
            ({"LANGUAGE": "de:ru_RU:en", "LC_ALL": "en"}, "ru"),
            ({"LANGUAGE": "POSIX:ru"}, "en"),
            ({"LANG": "rubbish"}, "en"),
        ]
        for env, expected in cases:
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                self.assertEqual(Preferences(self.path).language, expected)
        Preferences(self.path).save("ru", "dark")
        with patch.dict(os.environ, LANGUAGE="en"):
            self.assertEqual(Preferences(self.path).language, "ru")

    def test_independent_edits_in_separate_windows(self):
        with patch.dict(os.environ, LANGUAGE="ru"):
            a, b = Preferences(self.path), Preferences(self.path)
            a.save("en", "system")
            b.save("ru", "dark")
            loaded = Preferences(self.path)
            self.assertEqual((loaded.language, loaded.theme), ("en", "dark"))

    def test_non_destructive_stale_favorites(self):
        a, b = Favorites(self.path), Favorites(self.path)
        a.toggle("acetic")
        b.toggle("citric")
        self.assertEqual(b.keys, ["citric", "acetic"])
        a.toggle("citric")  # Both windows intended to add the same key.
        self.assertEqual(a.keys, b.keys)
        b.toggle("acetic")
        self.assertEqual(Favorites(self.path).keys, ["citric"])

    def test_concurrent_writers(self):
        keys = list(CATALOG)[:8]
        states = [Favorites(self.path) for _ in keys]
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertTrue(all(list(pool.map(Favorites.toggle, states, keys))))
        self.assertCountEqual(Favorites(self.path).keys, keys)
        self.assertEqual(list(self.folder.iterdir()), [self.path])
        self.assertEqual(self.folder.stat().st_mode & 0o077, 0)

    def test_invalid_key_rejected_before_save(self):
        state = Favorites(self.path)
        for key in ["", "a\x00b", "citrïc", "../outside", "a" * 129, 1, None]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                state.toggle(key)
        self.assertFalse(self.path.exists())
        self.assertEqual(state._decode(list(CATALOG | STOCK_MAP)), list(CATALOG | STOCK_MAP))

    def test_corruption_after_initial_load(self):
        self.folder.mkdir()
        for case in (b"\x00", b"[" * 30000, b'["bad\\nkey"]', b"[]" + b" " * 65536):
            self.path.unlink(missing_ok=True)
            favorites = Favorites(self.path)
            self.path.write_bytes(case)
            with self.assertRaises(OSError):
                favorites.toggle("citric")
            self.assertEqual(self.path.read_bytes(), case)
        self.path.unlink()
        prefs = Preferences(self.path)
        payload = b'{"language":"ru","language":"en","theme":"dark"}'
        self.path.write_bytes(payload)
        with self.assertRaises(OSError):
            prefs.save("ru", "dark")
        self.assertEqual(self.path.read_bytes(), payload)

    def test_replaced_directory_and_file(self):
        state = Favorites(self.path)
        outside = self.home / "outside"
        outside.mkdir()
        self.folder.symlink_to(outside, target_is_directory=True)
        self.assertTrue(Preferences(self.path).error)
        with self.assertRaises(OSError):
            state.toggle("citric")
        self.assertEqual(list(outside.iterdir()), [])
        self.folder.unlink()
        self.folder.mkdir()
        self.path.symlink_to(outside / "file")
        with self.assertRaises(OSError):
            state.toggle("citric")
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(list(outside.iterdir()), [])

    def test_held_lock_and_write_failure(self):
        state = Favorites(self.path)
        state.toggle("acetic")
        fd = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX)
        with self.assertRaises(BlockingIOError):
            state.toggle("citric")
        fcntl.flock(fd, fcntl.LOCK_UN)
        with patch("chemistry.storage.os.fsync", side_effect=OSError), self.assertRaises(OSError):
            state.toggle("citric")
        self.assertEqual(Favorites(self.path).keys, ["acetic"])
        self.assertEqual(list(self.folder.iterdir()), [self.path])
