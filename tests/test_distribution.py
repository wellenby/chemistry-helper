"""Public identity, packaged assets, and staging invariants."""

import configparser
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from chemistry import APP_ID, VERSION
from tools import install_tree
from tools.stage_engine import stage

ROOT = Path(__file__).resolve().parents[1]


class Distribution(unittest.TestCase):
    def test_identity_and_screenshots(self):
        meta = ElementTree.parse(ROOT / "data" / f"{APP_ID}.metainfo.xml")
        self.assertEqual(meta.findtext("id"), APP_ID)
        self.assertEqual(meta.findtext("launchable"), f"{APP_ID}.desktop")
        self.assertEqual(meta.findtext("project_license"), "MIT")
        self.assertEqual(meta.find("releases/release").attrib["version"], VERSION)
        home = "https://github.com/wellenby/chemistry-helper"
        self.assertEqual(meta.findtext("url[@type='homepage']"), home)
        shots = meta.findall("screenshots/screenshot/image")
        self.assertGreaterEqual(len(shots), 2)
        for shot in shots:
            prefix = f"https://raw.githubusercontent.com/wellenby/chemistry-helper/v{VERSION}/screenshots/"
            self.assertTrue(shot.text.startswith(prefix))
            name = shot.text.removeprefix(prefix)
            self.assertEqual(name, Path(name).name)
            with (ROOT / "screenshots" / name).open("rb") as stream:
                self.assertEqual(stream.read(8), b"\x89PNG\r\n\x1a\n")
        desktop = configparser.ConfigParser(interpolation=None)
        desktop.read(ROOT / "data" / f"{APP_ID}.desktop")
        self.assertEqual(desktop["Desktop Entry"]["Icon"], APP_ID)
        self.assertEqual(desktop["Desktop Entry"]["Exec"], "chemistry-helper")

    def test_bundle_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            install_tree.install(root)
            self.assertTrue((root / "share/licenses" / APP_ID / "iphreeqc/NOTICE").is_file())
            app = root / "lib/chemistry-helper"
            self.assertTrue((app / "chemistry/_build.py").is_file())
            self.assertFalse(any(root.rglob("__pycache__")))
            with self.assertRaises(FileExistsError):
                install_tree.install(root)
            result = subprocess.run(
                [sys.executable, "-IB", str(root / "bin/chemistry-helper"), "--version"],
                capture_output=True,
                check=True,
                timeout=5,
                cwd=directory,
                text=True,
            )
            self.assertEqual(result.stdout.strip(), f"Chemistry Helper {VERSION}")

    def test_no_staging_of_wrong_native_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checksums = {path: "0" * 64 for path in install_tree.SHA}
            with patch.object(install_tree, "SHA", checksums), self.assertRaises(ValueError):
                install_tree.install(root)
            self.assertFalse(list(root.iterdir()))
            (root / "native").mkdir()
            (root / "file").write_bytes(b"bogus")
            with self.assertRaises(ValueError):
                stage(root / "file", root)
            self.assertFalse((root / "_build.py").exists())

    def test_refuse_nonempty_staging_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prefix = root / "prefix"
            prefix.mkdir()
            (prefix / "bin").symlink_to(root, target_is_directory=True)
            with self.assertRaises(FileExistsError):
                install_tree.install(prefix)
            self.assertFalse((root / "chemistry-helper").exists())

    def test_source_checkout_before_build(self):
        from chemistry import thermo

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            (root / "tools/build_engine.sh").touch()
            with (
                patch.object(thermo, "__file__", str(root / "chemistry/thermo.py")),
                self.assertRaisesRegex(ArithmeticError, "tools/build_engine.sh"),
            ):
                thermo.solve("water", 0, 25, "water", 0, 25, 25)

    def test_bad_tarball_cannot_replace_the_engine(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "bad.tar.gz"
            archive.write_bytes(b"not a source archive")
            result = subprocess.run(
                ["sh", str(ROOT / "tools/build_engine.sh"), str(archive)],
                text=True,
                capture_output=True,
                timeout=5,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Installed IPhreeqc", result.stdout)
