"""Local IPhreeqc adapter. Executed in a short-lived isolated interpreter."""

from __future__ import annotations

import ctypes as ct
import errno
import hashlib
import itertools
import json
import math
import os
import resource
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chemistry.phases import PHASES
from chemistry.stocks import STOCK_MAP
from chemistry.thermo import CURVE_INTERVALS, MAX_PH_STEP, MAX_POINTS, WorkerExit, validate

try:
    # Packaged builds generate this from the final architecture-specific ELF.
    from chemistry._build import ENGINE_SHA256
except ModuleNotFoundError as exc:
    if exc.name != "chemistry._build":
        raise
    ENGINE_SHA256 = "5fa8192244a0a15ae6d6d3b1426d4869d12daeb57b4c20cdc42556b563248966"

NATIVE = Path(__file__).resolve().with_name("native")
LIB = NATIVE / "libiphreeqc-3.9.0.so"
DB = NATIVE / "aqueous.dat"
SHA = {
    LIB: ENGINE_SHA256,
    DB: "6d7753ad1220fa507625c8512e883e98f64fdd86ff6de0771358e7dc07b25d1c",
}
MASTER = {
    "Fe(2)": "Fer",
    "Fe(3)": "Fe",
    "N(-3)": "Amm",
    "N(5)": "N",
    "C(4)": "C",
    "S(6)": "S",
    "Co(2)": "Co",
    "Cu(2)": "Cu",
    "Mn(2)": "Mn",
}


class IntegrityError(Exception):
    """The engine or database differs from the packaged version."""


class Engine:
    def __init__(self):
        for asset, expected in SHA.items():
            with asset.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != expected:
                raise IntegrityError("Native asset integrity check failed")
        lib = self.lib = ct.CDLL(os.fspath(LIB))
        lib.CreateIPhreeqc.argtypes = ()
        lib.DestroyIPhreeqc.argtypes = (ct.c_int,)
        for name in ("LoadDatabase", "RunString"):
            getattr(lib, name).argtypes = (ct.c_int, ct.c_char_p)
        for name in ("SetSelectedOutputFileOn", "SetSelectedOutputStringOn"):
            getattr(lib, name).argtypes = (ct.c_int, ct.c_int)
        for name in ("GetSelectedOutputString", "GetWarningString"):
            getattr(lib, name).argtypes = (ct.c_int,)
            getattr(lib, name).restype = ct.c_char_p
        self.id = lib.CreateIPhreeqc()
        if self.id < 0:
            raise OSError("PHREEQC initialization failed")
        if (
            lib.LoadDatabase(self.id, os.fsencode(DB))
            or lib.SetSelectedOutputFileOn(self.id, 0)
            or lib.SetSelectedOutputStringOn(self.id, 1)
        ):
            self.close()
            raise OSError("PHREEQC database or output initialization failed")
        self.warnings = False

    def close(self):
        self.lib.DestroyIPhreeqc(self.id)

    def evaluate(self, totals, temp, phases, detailed=False):
        # Replacing SOLUTION 1 and resetting the active phase inventory prevents
        # any material from carrying over to the next independent volume point.
        names = ["ph", "poh", "temp", "ionic_strength", "residual", "water_kg"]
        values = ['-LA("H+")', '-LA("OH-")', "TC", "MU", "CHARGE_BALANCE", 'TOT("water")']
        if detailed:
            values += [f'TOT("{MASTER.get(k, k)}")' for k in totals]
            values += [f'EQUI("{k}")' for k in phases]
            # Test the nominal feeds for pre-existing supersaturation before
            # allowing solids or gas to form in the combined batch.
            checks = candidates(totals) if not phases else []
            values += [f'SI("{k}")' for k in checks]
        headings = [f"h{i}" for i in range(len(values))]
        if detailed:
            headings.append("aq")
        lines = [
            "SELECTED_OUTPUT 1",
            "-reset false",
            "-high_precision true",
            "USER_PUNCH 1",
            "-headings " + " ".join(headings),
            "-start",
            "10 PUNCH " + ", ".join(values),
        ]
        if detailed:
            lines += [
                '20 a = SYS("aq", count, name$, type$, moles)',
                '30 t$=""',
                "40 FOR j=1 TO count",
                '50 IF moles(j)>1e-14 THEN t$= t$ + name$(j) + ":" + STR_F$(moles(j), 22, 16) + "|"',
                "60 NEXT j",
                "70 PUNCH t$",
            ]
        lines += ["-end", "SOLUTION 1", f"temp {temp:.15g}", "pH 7 charge", "units mol/kgw"]
        lines.extend(f"{MASTER.get(k, k)} {c:.16g}" for k, c in totals.items() if c > 0)
        if phases:
            lines += ["EQUILIBRIUM_PHASES 1", *(f"{name} 0 0" for name in phases)]
        lines.append("END")
        # A smaller Newton step helps concentrated Fe(III) mixtures. Reset the
        # default at every point because KNOBS persists between RunString calls.
        # The charge constraint and convergence tolerance stay unchanged.
        template = "\n".join(lines) + "\n"
        for attempt, guess in enumerate((7, 7, 4, 10, 2, 5, 9, 11, 0, 1, 3, 6, 8, 12, 13, 14)):
            source = template.replace("pH 7 charge", f"pH {guess} charge")
            source = f"KNOBS\n-iterations 500\n-step_size {5 if attempt else 100}\n" + source
            if not self.lib.RunString(self.id, source.encode("ascii")):
                break
        else:
            raise ArithmeticError("No convergence")
        warning = self.lib.GetWarningString(self.id)
        output = self.lib.GetSelectedOutputString(self.id)
        if warning is None or not output:
            raise ArithmeticError("Missing solver output")
        self.warnings |= bool(warning.strip())
        rows = output.decode("ascii").strip().splitlines()
        if len(rows) != (3 if phases else 2):
            raise ArithmeticError("Unexpected solution count")
        row = [s.strip() for s in rows[-1].strip().split("\t")]
        if len(row) != len(headings):
            raise ArithmeticError("Unexpected result width")
        numbers = list(map(float, row[: len(values)]))
        result = dict(zip(names, numbers[:6], strict=True))
        if (
            not all(math.isfinite(x) for x in numbers)
            or abs(result["residual"]) > 1e-8
            or result["ionic_strength"] < 0
            or result["water_kg"] <= 0
            or abs(temp - result["temp"]) > 1e-7
        ):
            raise ArithmeticError("Invalid equilibrium")
        if not detailed:
            return result["ph"]
        n = 6 + len(totals)
        if any(v < 0 for v in numbers[6:n]):
            raise ArithmeticError("Negative dissolved total")
        result["totals"] = dict(zip(totals, numbers[6:n], strict=True))
        result["phases"] = {
            k: v for k, v in zip(phases, numbers[n : n + len(phases)], strict=True) if v > 1e-12
        }
        if checks:
            result["supersaturated"] = [
                k for k, si in zip(checks, numbers[n + len(phases) :], strict=True) if si > 1e-5
            ]
        species = {}
        for pair in row[-1].split("|"):
            if not pair:
                continue
            key, raw = pair.rsplit(":", 1)
            key = key.replace("AmmH", "NH").replace("Fer", "Fe")
            amount = float(raw) / result["water_kg"]
            if not key or not 0 <= amount < math.inf:
                raise ArithmeticError("Invalid species amount")
            species[key] = species.get(key, 0.0) + amount
        result["species"] = species
        return result


def candidates(totals):
    present = {k for k in totals if totals[k] > 0}
    phases = [p.name for p in PHASES if present.issuperset(p.components)]
    if "C(4)" in present:
        phases.append("CO2(g)")
    return phases


def calculate(engine, args, curve):
    validate(*args)
    engine.warnings = False
    a, ca, va, b, cb, vb, temp = args
    left = {k: ca * v for k, v in STOCK_MAP[a].components.items()}
    right = {k: cb * v for k, v in STOCK_MAP[b].components.items()}
    feed = [engine.evaluate(t, temp, [], True) for t in (left, right)]
    keys = sorted(left.keys() | right.keys())

    def at(x, full=False):
        totals = {k: (va * left.get(k, 0) + x * right.get(k, 0)) / (va + x) for k in keys}
        phases = candidates(totals)
        r = engine.evaluate(totals, temp, phases, full)
        if full:
            r["candidates"] = phases
        return r

    result = at(vb, True)
    result["total_ml"] = va + vb
    factor = (va + vb) / 1000
    for name in ("residual", "water_kg"):
        result[name] *= factor
    result["phases"] = {k: factor * v for k, v in result["phases"].items()}
    result.update(feed=feed, warnings=engine.warnings, curve_ok=False)
    points = []
    if curve:
        end = min(10000.0, vb * 2)
        samples = {vb: result["ph"]}
        try:
            # Scale the fractions so the midpoint and endpoint are exact even
            # for inputs such as 0.1 mL. Do not duplicate the selected volume.
            queries = {end * (i / CURVE_INTERVALS) for i in range(CURVE_INTERVALS + 1)} - samples.keys()
            for _ in range(48):
                for x in sorted(queries):
                    samples[x] = at(x)
                queries = {
                    (x + y) / 2
                    for x, y in itertools.pairwise(sorted(samples))
                    if abs(samples[x] - samples[y]) > MAX_PH_STEP
                }
                if not queries or len(samples) + len(queries) > MAX_POINTS or queries & samples.keys():
                    break
            if not queries and all(0 <= ph <= 14 for ph in samples.values()):
                points = sorted(samples.items())
                result["curve_ok"] = True
        except ArithmeticError:
            pass
    result["warnings"] = engine.warnings
    return result, points


# RLIMIT_AS covers every mapping, including pre-existing debugger threads.
# Bound additional virtual address space without raising inherited limits.
EXTRA_ADDRESS_SPACE = 512 * 1024**2


def _address_space():
    try:
        pages = int(Path("/proc/self/statm").read_text(encoding="ascii").split()[0])
        size = pages * os.sysconf("SC_PAGE_SIZE")
    except (OSError, IndexError, ValueError):
        return None
    return size if size > 0 else None


def _tighten(key, soft, hard):
    current = resource.getrlimit(key)
    limits = tuple(
        cap if prev == resource.RLIM_INFINITY else min(cap, prev)
        for cap, prev in zip((soft, hard), current, strict=True)
    )
    if limits != current:
        resource.setrlimit(key, limits)


def _set_limits():
    _tighten(resource.RLIMIT_CORE, 0, 0)
    _tighten(resource.RLIMIT_CPU, 7, 8)
    baseline = _address_space()
    if baseline is not None:
        ceiling = baseline + EXTRA_ADDRESS_SPACE
        _tighten(resource.RLIMIT_AS, ceiling, ceiling)
    # If procfs is unavailable, retain the inherited AS limits. The CPU and
    # wall-clock budgets still apply and the input is a fixed-size request.


def _run():
    try:
        _set_limits()
    except (OSError, ValueError):
        return WorkerExit.LIMITS
    if sys.stdin is None or sys.stdin.isatty():
        return WorkerExit.INPUT
    try:
        data = sys.stdin.read(4097)
        if len(data) > 4096:
            return WorkerExit.INPUT
        message = json.loads(data)
        if not isinstance(message, list) or len(message) != 2:
            return WorkerExit.INPUT
        args, curve = message
        if not isinstance(args, list) or type(curve) is not bool:
            return WorkerExit.INPUT
        validate(*args)
    except (OSError, TypeError, ValueError, RecursionError):
        return WorkerExit.INPUT
    try:
        engine = Engine()
    except IntegrityError:
        return WorkerExit.INTEGRITY
    except (OSError, AttributeError) as exc:
        if getattr(exc, "errno", None) == errno.ENOMEM:
            return WorkerExit.MEMORY
        return WorkerExit.LOAD
    try:
        result = calculate(engine, args, curve)
        print(json.dumps(result, allow_nan=False))
    except (ArithmeticError, ValueError):
        return WorkerExit.EQUILIBRIUM
    finally:
        engine.close()
    return 0


def main():
    try:
        status = _run()
    except MemoryError:
        return WorkerExit.MEMORY
    if status == WorkerExit.INPUT:
        print("Запустите main.py из папки проекта. / Run main.py from the project folder.", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
