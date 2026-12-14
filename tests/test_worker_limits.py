"""Regression coverage for the worker's address space and diagnostics."""

import errno
import io
import json
import resource
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from chemistry import thermo, worker
from chemistry.i18n import configure

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ("copper-sulfate-pentahydrate", 0.025, 25, "sodium-hydroxide", 0.05, 25, 25)


class Limits(unittest.TestCase):
    def test_large_virtual_mapping(self):
        # Reserve virtual addresses only in a disposable child. The old worker
        # failed at read_bytes() even with very little resident memory in use.
        script = """
import mmap, sys
sys.path.insert(0, sys.argv[1])
from chemistry import worker
try:
    area = mmap.mmap(-1, 640 * 1024**2,
        flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS, prot=0)
except OSError:
    sys.exit(77)
sys.exit(worker.main())
"""
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-c", script, str(ROOT)],
            input=json.dumps([DEFAULT, True]),
            capture_output=True,
            text=True,
            timeout=12,
            check=False,
        )
        if proc.returncode == 77:
            self.skipTest("Host prohibits the virtual reservation")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result, curve = json.loads(proc.stdout)
        control, control_curve = thermo.solve(*DEFAULT)
        self.assertEqual(result["ph"], control.ph)
        self.assertEqual(result["phases"], control.phases)
        self.assertGreater(result["phases"]["Cu(OH)2"], 0)
        self.assertEqual([tuple(point) for point in curve], control_curve)

    def test_stricter_host_limits_are_preserved(self):
        with (
            patch.object(resource, "getrlimit", return_value=(24, 48)),
            patch.object(resource, "setrlimit") as setter,
        ):
            worker._tighten(resource.RLIMIT_AS, 100, 100)
            setter.assert_not_called()
            worker._tighten(resource.RLIMIT_AS, 36, 36)
            setter.assert_called_once_with(resource.RLIMIT_AS, (24, 36))

    def test_budget_is_incremental(self):
        with (
            patch.object(worker, "_address_space", return_value=1024**3),
            patch.object(resource, "getrlimit", return_value=(resource.RLIM_INFINITY,) * 2),
            patch.object(resource, "setrlimit") as setter,
        ):
            worker._set_limits()
            setter.assert_any_call(resource.RLIMIT_AS, (1536 * 1024**2,) * 2)
            setter.assert_any_call(resource.RLIMIT_CORE, (0, 0))
            setter.assert_any_call(resource.RLIMIT_CPU, (7, 8))

    def test_missing_procfs(self):
        with (
            patch.object(Path, "read_text", side_effect=PermissionError),
            patch.object(worker, "_tighten") as update,
        ):
            worker._set_limits()
            self.assertEqual(
                [call.args[0] for call in update.call_args_list],
                [resource.RLIMIT_CORE, resource.RLIMIT_CPU],
            )

    def test_hashing_is_streamed_and_rejects_changes(self):
        with (
            patch.object(Path, "read_bytes", side_effect=AssertionError("Unexpected whole-file read")),
            patch.object(worker, "SHA", {worker.LIB: "0" * 64}),
            patch.object(worker.ct, "CDLL") as load,
        ):
            with self.assertRaises(worker.IntegrityError):
                worker.Engine()
            load.assert_not_called()

    def test_build_specific_checksum_is_mandatory_when_present(self):
        script = """
import sys, types
sys.path.insert(0, sys.argv[1])
sys.modules["chemistry._build"] = types.SimpleNamespace(ENGINE_SHA256="0" * 64)
from chemistry import worker
assert worker.SHA[worker.LIB] == "0" * 64
try:
    worker.Engine()
except worker.IntegrityError:
    sys.exit(0)
sys.exit(1)
"""
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-c", script, str(ROOT)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_partial_initialization_releases_native_handle(self):
        with patch.object(worker.ct, "CDLL") as loader:
            lib = loader.return_value
            lib.CreateIPhreeqc.return_value = 22
            lib.LoadDatabase.return_value = 0
            lib.SetSelectedOutputFileOn.return_value = 0
            lib.SetSelectedOutputStringOn.return_value = -1
            with self.assertRaises(OSError):
                worker.Engine()
            lib.DestroyIPhreeqc.assert_called_once_with(22)

    def test_bad_request_rejected_without_native_loading(self):
        for data in (
            json.dumps([DEFAULT, 1]),
            json.dumps([DEFAULT[:-1], True]),
            json.dumps([[*DEFAULT[:-1], float("nan")], False]),
            json.dumps([DEFAULT, True]) + " " * 4097,
            "[" * 1800 + "]" * 1800,
            '{"args": [], "curve": false}',
        ):
            with (
                self.subTest(data=data[:60]),
                patch.object(worker, "_set_limits"),
                patch.object(sys, "stdin", io.StringIO(data)),
                patch.object(worker, "Engine") as load,
            ):
                self.assertEqual(worker._run(), thermo.WorkerExit.INPUT)
                load.assert_not_called()

    def test_real_worker_no_input(self):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(ROOT / "chemistry" / "worker.py")],
            input=b"",
            capture_output=True,
            timeout=4,
            check=False,
        )
        self.assertEqual(proc.returncode, thermo.WorkerExit.INPUT)
        self.assertIn(b"main.py", proc.stderr)
        self.assertNotIn(b"Traceback", proc.stderr)


class Diagnostics(unittest.TestCase):
    def tearDown(self):
        configure("ru")

    def test_memory_errors_at_startup(self):
        with (
            patch.object(worker, "_set_limits"),
            patch.object(sys, "stdin", io.StringIO(json.dumps([DEFAULT, True]))),
            patch.object(worker, "Engine", side_effect=MemoryError),
        ):
            self.assertEqual(worker.main(), thermo.WorkerExit.MEMORY)

    def test_messages_in_both_languages(self):
        for lang, words in (
            ("ru", ("памят", "времени", "загрузить", "контрольная", "равновесие", "код ос")),
            ("en", ("memory", "timed out", "load", "checksum", "equilibrium", "os error")),
        ):
            configure(lang)
            codes = thermo.WorkerExit
            errors = (
                codes.MEMORY,
                subprocess.TimeoutExpired("worker", 9),
                codes.LOAD,
                codes.INTEGRITY,
                codes.EQUILIBRIUM,
                PermissionError(errno.EACCES, "sensitive path"),
            )
            with patch("chemistry.thermo.subprocess.run") as launch:
                for event, word in zip(errors, words, strict=True):
                    if isinstance(event, int):
                        launch.side_effect = None
                        launch.return_value = subprocess.CompletedProcess([], event, stdout=b"", stderr=b"")
                    else:
                        launch.side_effect = event
                    with self.assertRaises(ArithmeticError) as caught:
                        thermo.solve(*DEFAULT)
                    message = str(caught.exception).lower()
                    self.assertIn(word, message)
                    self.assertNotIn("sensitive path", message)
