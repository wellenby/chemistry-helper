"""Public, validated interface to the isolated IPhreeqc worker."""

from __future__ import annotations

import csv
import errno
import io
import itertools
import json
import math
import re
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

from .equations import phase_equation
from .i18n import local, tr
from .phases import PHASES
from .stocks import STOCK_MAP


class WorkerExit(IntEnum):
    LOAD = 10
    INTEGRITY = 11
    MEMORY = 12
    LIMITS = 13
    INPUT = 14
    EQUILIBRIUM = 15


TIMEOUT = 9
CURVE_INTERVALS = 48
MAX_POINTS = 280
MAX_PH_STEP = 0.19
_PHASE_NAMES = frozenset(p.name for p in PHASES) | {"CO2(g)"}
_MEMORY_ERROR = (
    "Расчётному процессу не удалось выделить память. Проверьте ограничения памяти процесса.",
    "The solver could not allocate memory. Check its process memory limits.",
)
_TIMEOUT_ERROR = (
    f"Расчёт превысил лимит времени ({TIMEOUT} с). Если отладчик остановил worker.py, запустите main.py без отладки дочерних процессов.",
    f"Calculation timed out after {TIMEOUT} s. If the debugger paused worker.py, run main.py with subprocess debugging disabled.",
)
_WORKER_ERRORS = {
    WorkerExit.LOAD: (
        "Не удалось загрузить IPhreeqc или базу. Проверьте установку приложения и совместимость библиотеки с системой.",
        "Could not load IPhreeqc or its database. Check the installation and library compatibility.",
    ),
    WorkerExit.INTEGRITY: (
        "Контрольная сумма движка или базы не совпала. Переустановите приложение из надёжного источника.",
        "The engine or database checksum does not match. Reinstall the app from a trusted source.",
    ),
    WorkerExit.MEMORY: _MEMORY_ERROR,
    WorkerExit.LIMITS: (
        "Не удалось настроить ограничения ресурсов для расчёта.",
        "Could not configure resource limits for the solver.",
    ),
    WorkerExit.INPUT: (
        "Расчётный процесс не получил корректные входные данные.",
        "The solver did not receive valid input.",
    ),
    WorkerExit.EQUILIBRIUM: (
        "Равновесие не найдено. Проверьте состав и концентрации. Прогноз недоступен.",
        "Equilibrium could not be determined. Check the composition and concentrations.",
    ),
    -signal.SIGXCPU: (
        "Исчерпано процессорное время расчёта.",
        "The solver exceeded its CPU time limit.",
    ),
}


@dataclass(frozen=True)
class Equilibrium:
    ph: float
    poh: float
    temp: float
    ionic_strength: float
    residual: float
    water_kg: float
    totals: dict[str, float]  # Dissolved master components in mol/kg water
    species: dict[str, float]  # Aqueous species in mol/kg water
    phases: dict[str, float]  # Precipitated solids and released CO2, mol in batch
    feed: list[dict]  # Both analytical feeds before allowing precipitation
    total_ml: float
    candidates: list[str]
    warnings: bool
    curve_ok: bool

    @property
    def gas(self):
        return self.phases.get("CO2(g)", 0.0)

    @property
    def solids(self):
        return {name: mol for name, mol in self.phases.items() if name != "CO2(g)"}


def validate(a, ca, va, b, cb, vb, temp):
    for key, c, v in ((a, ca, va), (b, cb, vb)):
        if not isinstance(key, str) or key not in STOCK_MAP:
            raise ValueError(tr("Вещество не входит в модель смешивания."))
        if any(type(x) not in (int, float) for x in (c, v, temp)):
            raise ValueError(tr("Нужны числовые концентрации и объёмы."))
        if not 0.001 <= v <= 10000:
            raise ValueError(tr("Объём каждого раствора должен быть от 0,001 до 10 000 мл."))
        if key == "water":
            if c != 0:
                raise ValueError(tr("Для воды концентрация растворённого вещества должна быть нулевой."))
        elif not 1e-7 <= c <= 0.1:
            raise ValueError(tr("Введите концентрацию от 10⁻⁷ до 0,1 моль/л."))
    if not 5 <= temp <= 80:
        raise ValueError(
            local("Введите температуру от 5 до 80 °C.", "Enter a temperature from 5 to 80 °C.")
        )


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _check_solution(row, components, temp):
    """Keep malformed native results out of the GTK callbacks and CSV."""
    for field in ("ph", "poh", "temp", "ionic_strength", "residual", "water_kg"):
        if not _number(row[field]):
            raise ValueError
    if abs(row["temp"] - temp) > 1e-7 or row["ionic_strength"] < 0 or row["water_kg"] <= 0:
        raise ValueError
    for field in ("totals", "species", "phases"):
        amounts = row[field]
        if not isinstance(amounts, dict) or any(
            not key or not _number(v) or v < 0 for key, v in amounts.items()
        ):
            raise ValueError
    if row["totals"].keys() != components or not row["phases"].keys() <= _PHASE_NAMES:
        raise ValueError
    # These are the only free-form keys exported to CSV. Limit them to the
    # pinned database's notation and reject spreadsheet formula prefixes.
    if any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9()+-]*", name) for name in row["species"]):
        raise ValueError
    for field in ("candidates", "supersaturated"):
        names = row.get(field, [])
        if not isinstance(names, list) or not _PHASE_NAMES.issuperset(names):
            raise ValueError


def _response(data, args, curve):
    a, _, va, b, _, vb, temp = args
    result, points = json.loads(data)
    state = Equilibrium(**result)
    if (
        type(state.warnings) is not bool
        or type(state.curve_ok) is not bool
        or not _number(state.total_ml)
        or state.total_ml != va + vb
        or not isinstance(state.feed, list)
        or not isinstance(points, list)
        or state.curve_ok != bool(points)
        or (points and not CURVE_INTERVALS < len(points) <= MAX_POINTS)
    ):
        raise ValueError
    left = STOCK_MAP[a].components.keys()
    right = STOCK_MAP[b].components.keys()
    _check_solution(result, left | right, temp)
    for feed, components in zip(state.feed, (left, right), strict=True):
        _check_solution(feed, components, temp)
    if points:
        if not curve or points[0][0] != 0 or points[-1][0] != min(10000.0, vb * 2):
            raise ValueError
        if any(not _number(x) or not _number(y) or not 0 <= y <= 14 for x, y in points):
            raise ValueError
        if [vb, state.ph] not in points or any(
            x >= u or abs(y - v) > MAX_PH_STEP for (x, y), (u, v) in itertools.pairwise(points)
        ):
            raise ValueError
    return state, [tuple(point) for point in points]


def solve(a, ca, va, b, cb, vb, temp, *, curve=True):
    """Run a bounded computation outside GTK. No user text reaches PHREEQC."""
    args = a, ca, va, b, cb, vb, temp
    validate(*args)
    if type(curve) is not bool:
        raise ValueError(local("Некорректный параметр графика.", "Invalid curve option."))
    worker = Path(__file__).with_name("worker.py").resolve()
    root = worker.parent.parent
    if (
        not (worker.parent / "native/libiphreeqc-3.9.0.so").is_file()
        and (root / "tools/build_engine.sh").is_file()
    ):
        raise ArithmeticError(
            local(
                "Сначала соберите IPhreeqc командой sh tools/build_engine.sh из папки проекта.",
                "Build IPhreeqc first. Run sh tools/build_engine.sh in the project directory.",
            )
        )
    try:
        with tempfile.TemporaryDirectory(prefix="ch-") as workdir:
            proc = subprocess.run(
                [sys.executable, "-I", "-B", str(worker)],
                cwd=workdir,
                input=json.dumps([args, curve], allow_nan=False).encode("ascii"),
                capture_output=True,
                timeout=TIMEOUT,
                check=False,
            )
    except subprocess.TimeoutExpired as exc:
        raise ArithmeticError(local(*_TIMEOUT_ERROR)) from exc
    except (MemoryError, OSError) as exc:
        if isinstance(exc, MemoryError) or exc.errno == errno.ENOMEM:
            raise ArithmeticError(local(*_MEMORY_ERROR)) from exc
        raise ArithmeticError(
            local(
                f"Ошибка запуска расчётного процесса (код ОС {exc.errno}). Проверьте Python и временный каталог.",
                f"Failed to launch the solver (OS error {exc.errno}). Check Python and the temporary directory.",
            )
        ) from exc
    if proc.returncode:
        messages = _WORKER_ERRORS.get(proc.returncode)
        if messages is not None:
            raise ArithmeticError(local(*messages))
        if b"MemoryError" in (proc.stderr or b""):
            raise ArithmeticError(local(*_MEMORY_ERROR))
        raise ArithmeticError(
            local(
                f"Расчётный процесс завершился с ошибкой (код {proc.returncode}).",
                f"The solver exited unexpectedly (code {proc.returncode}).",
            )
        )
    try:
        return _response(proc.stdout, args, curve)
    except (ValueError, TypeError, LookupError, OverflowError, RecursionError) as exc:
        raise ArithmeticError(
            local("Ошибка чтения результата.", "Could not read the calculation result.")
        ) from exc


def report(args, result, points):
    """Machine-readable, locale-independent snapshot, including assumptions."""
    stream = io.StringIO(newline="")
    out = csv.writer(stream)
    out.writerow(["quantity", "component", "value", "unit"])
    out.writerow(["model", "IPhreeqc 3.9.0", "MINTEQ v4 subset, no solute redox", ""])
    out.writerow(["assumption", "initial water", 1, "kg/L"])
    out.writerow(["assumption", "CO2 escape threshold", 1, "atm"])
    out.writerow(["assumption", "additive volumes, isothermal", "", ""])
    for tag, idx in (("A", 0), ("B", 3)):
        key, c, v = args[idx : idx + 3]
        out.writerow([tag, key, STOCK_MAP[key].formula, ""])
        out.writerow([tag, "c", c, "mol/L"])
        out.writerow([tag, "V", v, "mL"])
        feed = result.feed[idx // 3]
        out.writerow([tag, "pH_before_phase_separation", feed["ph"], ""])
        for name in feed.get("supersaturated", []):
            out.writerow([tag, "supersaturated", name, ""])
    for name, value, unit in (
        ("temperature", result.temp, "degC"),
        ("volume", result.total_ml, "mL"),
        ("water", result.water_kg, "kg"),
        ("pH", result.ph, ""),
        ("pOH", result.poh, ""),
        ("ionic_strength", result.ionic_strength, "mol/kgw"),
        ("charge_residual", result.residual, "eq"),
        ("solver_warning", int(result.warnings), ""),
        ("complete_curve", int(result.curve_ok), ""),
    ):
        out.writerow(["mixture", name, value, unit])
    for name in result.candidates:
        out.writerow(["gas" if name == "CO2(g)" else "solid", name, result.phases.get(name, 0), "mol"])
    for name in result.phases:
        out.writerow(["equation", name, phase_equation(name), ""])
    for group, values in (("dissolved_total", result.totals), ("species", result.species)):
        for name, value in values.items():
            out.writerow([group, name, value, "mol/kgw"])
    out.writerow(["curve", "V_B_mL", "pH", ""])
    for x, y in points:
        if math.isfinite(y):
            out.writerow(["point", x, y, ""])
    return stream.getvalue()
