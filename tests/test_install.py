"""Private GNOME launcher integration with a disposable XDG data directory."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install


class Installer(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.data = self.home / 'Приложения 100% "A" $var'
        self.apps = self.data / "applications"
        self.apps.mkdir(parents=True)
        self.entry = self.apps / f"{install.APP_ID}.desktop"

    def launch(self, *args, root=install.SOURCE, success=True):
        result = subprocess.run(
            [sys.executable, str(root / "install.py"), *args],
            env={**os.environ, "XDG_DATA_HOME": str(self.data), "HOME": str(self.home)},
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    @unittest.skipIf(os.geteuid() == 0, "CLI deliberately refuses root")
    def test_full_update_and_uninstall(self):
        favorites = self.data / install.APP_ID / "favorites.json"
        favorites.parent.mkdir()
        favorites.write_text('["acetic"]')
        self.launch()
        first, digest = install.previous(self.entry)
        self.assertEqual(install.fingerprint(first), digest)
        self.assertTrue((first / "LICENSE").is_file())
        self.assertTrue((first / "chemistry/native/NOTICE").is_file())
        self.assertFalse(any(first.rglob("__pycache__")))
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", str(self.entry)], check=True)
        self.launch()
        self.assertFalse(first.exists())
        second, digest = install.previous(self.entry)
        self.assertNotEqual(first, second)
        self.assertEqual(install.fingerprint(second), digest)
        self.launch("--uninstall", root=second)
        self.assertFalse(self.entry.exists())
        self.assertFalse(second.exists())
        self.assertEqual(favorites.read_text(), '["acetic"]')
        self.launch("--uninstall")

    @unittest.skipIf(os.geteuid() == 0, "CLI deliberately refuses root")
    def test_modified_files_are_preserved(self):
        self.launch()
        first, _ = install.previous(self.entry)
        edited = first / "main.py"
        edited.write_text("# user edit")
        self.launch()
        second, _ = install.previous(self.entry)
        link = second / "backup"
        link.symlink_to(edited)
        self.launch("--uninstall")
        self.assertTrue(link.is_symlink())
        self.assertEqual(edited.read_text(), "# user edit")

    def test_incomplete_or_corrupt_update_keeps_old_release(self):
        install.publish(self.entry, None)
        old = install.previous(self.entry)
        root = self.home / "source"
        shutil.copytree(old[0], root)
        with patch.object(install, "SOURCE", root):
            for name in ("chemistry/window.py", "chemistry/native/aqueous.dat"):
                file = root / name
                original = file.read_bytes()
                if file.suffix == ".py":
                    file.unlink()
                else:
                    file.write_bytes(b"corrupt")
                with self.subTest(name=name), self.assertRaises((OSError, ValueError)):
                    install.publish(self.entry, old)
                file.write_bytes(original)
                self.assertEqual(install.previous(self.entry), old)
            stylesheet = root / "assets/style.css"
            stylesheet.unlink()
            stylesheet.symlink_to(old[0] / "assets/style.css")
            with self.assertRaises(OSError):
                install.publish(self.entry, old)
        self.assertCountEqual(self.data.iterdir(), [self.apps, old[0]])

    def test_unmanaged_launcher_and_interrupted_update(self):
        self.entry.write_text("custom desktop entry")
        with self.assertRaises(ValueError):
            install.previous(self.entry)
        with self.assertRaises(FileExistsError):
            install.publish(self.entry, None)
        self.assertEqual(self.entry.read_text(), "custom desktop entry")
        self.entry.unlink()
        install.publish(self.entry, None)
        old = install.previous(self.entry)
        with patch.object(Path, "replace", side_effect=OSError), self.assertRaises(OSError):
            install.publish(self.entry, old)
        self.assertEqual(install.previous(self.entry), old)
        self.assertCountEqual(self.data.iterdir(), [self.apps, old[0]])
        self.assertEqual(list(self.apps.iterdir()), [self.entry])

    def test_edited_launcher_during_update(self):
        install.publish(self.entry, None)
        old = install.previous(self.entry)
        self.entry.write_text("changed by another program")
        with self.assertRaises(ValueError):
            install.publish(self.entry, old)
        self.assertEqual(self.entry.read_text(), "changed by another program")
        self.assertCountEqual(self.data.iterdir(), [self.apps, old[0]])

    def test_links_and_fifos(self):
        other = self.home / "elsewhere"
        other.mkdir()
        self.entry.symlink_to(other / "target")
        with self.assertRaises(OSError):
            install.previous(self.entry)
        self.entry.unlink()
        os.mkfifo(self.entry)
        with self.assertRaises(ValueError):
            install.previous(self.entry)
        self.entry.unlink()
        self.apps.rmdir()
        self.apps.symlink_to(other, target_is_directory=True)
        self.launch(success=False)
        self.assertEqual(list(other.iterdir()), [])

    def test_refuse_privileged_install(self):
        with (
            patch.object(os, "geteuid", return_value=0),
            patch.object(sys, "argv", ["install.py"]),
            self.assertRaises(ValueError),
        ):
            install.main()
