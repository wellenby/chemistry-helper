"""Charge-balance model for a restricted set of aqueous stocks at 25 °C."""

from __future__ import annotations

import csv
import io
import itertools
import math
import re
from dataclasses import dataclass
from decimal import Decimal

from .i18n import local, tr
from .model import CATALOG, pretty

STOCKS = (
    "acetic",
    "hydrochloric",
    "nitric",
    "phosphoric",
    "citric",
    "sodium-hydroxide",
    "potassium-hydroxide",
    "ammonia",
    "sodium-chloride",
    "potassium-chloride",
    "water",
)
FIXED = {
    "hydrochloric": ("Cl-",),
    "nitric": ("NO3-",),
    "sodium-hydroxide": ("Na+",),
    "potassium-hydroxide": ("K+",),
    "sodium-chloride": ("Na+", "Cl-"),
    "potassium-chloride": ("K+", "Cl-"),
    "water": (),
}
ACIDS = {
    "acetic": ("CH3COOH", "CH3COO-"),
    "phosphoric": ("H3PO4", "H2PO4-", "HPO4--", "PO4---"),
    "citric": ("C6H8O7", "C6H7O7-", "C6H6O7--", "C6H5O7---"),
}
KW = 1e-14


def parse_number(raw: str) -> float:
    """Parse one decimal or scientific number without thousands separators."""
    # The entry reserves a 33rd character as an overflow sentinel. Check it
    # before stripping so a truncated, space-padded paste cannot pass.
    if not isinstance(raw, str) or len(raw) > 32:
        raise ValueError(tr("Введите число, например 0,01 или 1e-2."))
    text = raw.strip()
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]{1,3})?", text):
        raise ValueError(tr("Введите число, например 0,01 или 1e-2."))
    entered = Decimal(text.replace(",", "."))
    result = float(entered)
    if not math.isfinite(result) or (result == 0 and entered):
        raise ValueError(tr("Число вне допустимого диапазона."))
    # Do not silently turn a fractional coefficient into an integer or
    # round an out-of-range value onto a permitted boundary.
    if Decimal(str(result)) != entered:
        raise ValueError(
            local(
                "Слишком много значащих цифр. Округлите число.",
                "Too many significant digits. Round the number.",
            )
        )
    return result


def display_species(key: str) -> str:
    base = key.rstrip("+-")
    charge = key[len(base) :]
    return pretty(base) + {"": "", "+": "⁺", "-": "⁻", "--": "²⁻", "---": "³⁻"}[charge]


def formula(key: str) -> str:
    return "H2O" if key == "water" else CATALOG[key].formula


@dataclass(frozen=True, slots=True)
class Mixture:
    ph: float
    total_ml: float
    ionic_strength: float
    species: dict[str, float]
    residual: float
    davies: bool = False


def _check(key, concentration, volume):
    if not isinstance(key, str) or key not in STOCKS:
        raise ValueError(tr("Вещество не входит в модель смешивания."))
    if any(type(v) not in (int, float) for v in (concentration, volume)):
        raise ValueError(tr("Нужны числовые концентрации и объёмы."))
    if not 0.001 <= volume <= 10000:
        raise ValueError(tr("Объём каждого раствора должен быть от 0,001 до 10 000 мл."))
    if key == "water":
        if concentration != 0:
            raise ValueError(tr("Для воды концентрация растворённого вещества должна быть нулевой."))
    elif not 1e-7 <= concentration <= 0.1:
        raise ValueError(tr("Введите концентрацию от 10⁻⁷ до 0,1 моль/л."))


def _equilibrium(a, ca, va, b, cb, vb, gamma):
    # vb = 0 is also evaluated internally for the origin of the curve.
    volume = va + vb
    fixed = {}
    families = []
    ammonia = 0.0
    for key, c, v in ((a, ca, va), (b, cb, vb)):
        t = c * v / volume
        if key in FIXED:
            for ion in FIXED[key]:
                fixed[ion] = fixed.get(ion, 0.0) + t
        elif key in ACIDS:
            r = CATALOG[key]
            # Successive concentration ratios carry gamma_(i-1)/gamma_i.
            constants = tuple(
                10**-p * gamma ** (1 - 2 * i) for i, p in enumerate((r.pk, *r.steps), start=1)
            )
            families.append((t, ACIDS[key], constants))
        elif key == "ammonia":
            ammonia += t
        else:
            raise ValueError(tr("Неизвестный электролит."))

    fixed_charge = math.fsum(v if k.endswith("+") else -v for k, v in fixed.items())
    ammonium_ka = KW / 10 ** -CATALOG["ammonia"].pk

    def balance(p, concentrations=None):
        activity = 10**-p
        h = activity / gamma
        oh = KW / (activity * gamma)
        n = ammonia * h / (h + ammonium_ka)
        if concentrations is not None:
            concentrations.update({"H+": h, "OH-": oh})
            if ammonia:
                concentrations["NH4+"] = n
                concentrations["NH3"] = ammonia * ammonium_ka / (h + ammonium_ka)
        charges = [fixed_charge, h, -oh, n]
        for total, names, ks in families:
            weights = [1.0]
            for k in ks:
                weights.append(weights[-1] * k / activity)
            scale = total / math.fsum(weights)
            for charge, (species, w) in enumerate(zip(names, weights, strict=True)):
                amount = scale * w
                charges.append(-charge * amount)
                if concentrations is not None:
                    concentrations[species] = concentrations.get(species, 0.0) + amount
        return math.fsum(charges)

    # Net charge strictly decreases with pH for the systems above.
    lo, hi = 0.0, 14.0
    for _ in range(54):
        p = (lo + hi) / 2
        if balance(p) > 0:
            lo = p
        else:
            hi = p
    p = (lo + hi) / 2
    if abs(p - 7) < 1e-11:
        p = 7.0
    ions = dict(fixed)
    error = balance(p, ions)
    if not math.isfinite(error) or abs(error) > 1e-12:
        raise ArithmeticError(tr("Не выполнен баланс зарядов. Результат скрыт."))
    strength = 0.5 * math.fsum((k.count("+") - k.count("-")) ** 2 * v for k, v in ions.items())
    return Mixture(p, volume, strength, ions, error)


def _solve(a, ca, va, b, cb, vb, davies):
    # Iterate the activity coefficient of a monovalent ion. For charges
    # z=2 and z=3 the same law gives gamma**4 and gamma**9 respectively.
    gamma = 1.0
    for _ in range(40):
        result = _equilibrium(a, ca, va, b, cb, vb, gamma)
        if not davies:
            return result
        ionic = result.ionic_strength
        if ionic > 0.5:
            raise ValueError(tr("Ионная сила вне принятого диапазона модели Дэвиса."))
        root = math.sqrt(ionic)
        new = 10 ** (-0.509 * (root / (1 + root) - 0.3 * ionic))
        if abs(new - gamma) < 1e-12:
            return Mixture(result.ph, result.total_ml, ionic, result.species, result.residual, True)
        gamma = new
    raise ArithmeticError(tr("Не удалось согласовать ионную силу с коэффициентами активности."))


def mix(a: str, ca: float, va: float, b: str, cb: float, vb: float, *, davies=False) -> Mixture:
    _check(a, ca, va)
    _check(b, cb, vb)
    return _solve(a, ca, va, b, cb, vb, davies)


def series(a, ca, va, b, cb, vb, *, davies=False):
    """Sample a variable dose of B. Return no plot if refinement fails."""
    _check(a, ca, va)
    _check(b, cb, vb)
    end = min(10000.0, vb * 2)
    # Compute fractions first to reproduce the midpoint and endpoint exactly.
    # Prefer the user dose and equivalence over almost identical grid samples.
    xs = {0.0, end, vb}
    eq = equivalence_ml(a, ca, va, b, cb)
    if eq is not None and 0 < eq <= end and not math.isclose(eq, vb, rel_tol=1e-14):
        xs.add(eq)
    anchors = tuple(xs)
    for i in range(1, 80):
        x = end * (i / 80)
        if not any(math.isclose(x, anchor, rel_tol=1e-14) for anchor in anchors):
            xs.add(x)
    samples = {x: _solve(a, ca, va, b, cb, x, davies).ph for x in xs}
    # At the allowed 10^7 volume ratio, even 32 bisections can leave
    # adjacent points over a full pH unit apart near the origin.
    for _ in range(48):
        keys = sorted(samples)
        new = [(x + y) / 2 for x, y in itertools.pairwise(keys) if abs(samples[x] - samples[y]) > 0.12]
        if not new:
            return sorted(samples.items())
        if len(samples) + len(new) > 512:
            return []
        for x in new:
            samples[x] = _solve(a, ca, va, b, cb, x, davies).ph
    return []


def relation(a, b):
    """Describe the acid/base process without inventing a unique product."""
    pair = {a, b}
    if pair == {"water"}:
        return tr("Чистая вода"), "2 H₂O ⇌ H₃O⁺ + OH⁻"
    if "water" in pair:
        return tr("Разбавление водой"), "c₂ = c₁V₁ / V₂"
    if a == b:
        return tr("Одинаковое вещество"), "c = (c₁V₁ + c₂V₂) / (V₁ + V₂)"
    acid = next((k for k in pair if k in ACIDS or k in ("hydrochloric", "nitric")), None)
    base = next((k for k in pair if k in ("sodium-hydroxide", "potassium-hydroxide", "ammonia")), None)
    if acid and base:
        acceptor, product = ("NH₃", "NH₄⁺") if base == "ammonia" else ("OH⁻", "H₂O")
        if acid not in ACIDS:
            if base == "ammonia":
                return tr("Перенос протона"), "H₃O⁺ + NH₃ → NH₄⁺ + H₂O"
            return tr("Нейтрализация"), "H₃O⁺ + OH⁻ → 2 H₂O"
        names = ACIDS[acid]
        title = "Первая ступень" if len(names) > 2 else "Перенос протона"
        return tr(title), f"{pretty(names[0])} + {acceptor} ⇌ {display_species(names[1])} + {product}"
    return tr("Баланс зарядов"), "Σ zᵢcᵢ = 0"


def equivalence_ml(a, ca, va, b, cb):
    """Single stoichiometric endpoint for 1:1 reactions with a strong partner."""
    acid_keys = {"acetic", "hydrochloric", "nitric"}
    base_keys = {"sodium-hydroxide", "potassium-hydroxide", "ammonia"}
    if {a, b} == {"acetic", "ammonia"} or not (
        (a in acid_keys and b in base_keys) or (b in acid_keys and a in base_keys)
    ):
        return None
    return ca * va / cb


def report(args, result, points):
    """UTF-8 CSV with a stable schema, SI-derived units and ASCII numbers."""
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["section", "quantity", "value", "unit", "volume_B_mL"])
    model = "davies-0.509-molar-v1" if result.davies else "ideal-aqueous-v1"
    writer.writerow(["model", model, 25, "degC", ""])
    for tag, key, c, v in [("A", *args[:3]), ("B", *args[3:])]:
        writer.writerow([tag, "formula", formula(key), "", ""])
        writer.writerow([tag, "concentration", c, "mol/L", ""])
        writer.writerow([tag, "volume", v, "mL", ""])
    for key, value, unit in [
        ("volume", result.total_ml, "mL"),
        ("pH", result.ph, ""),
        ("ionic_strength", result.ionic_strength, "mol/L"),
        ("net_charge", result.residual, "mol/L"),
    ]:
        writer.writerow(["result", key, value, unit, ""])
    eq = equivalence_ml(*args[:5])
    if eq is not None:
        writer.writerow(["result", "stoichiometric_volume_B", eq, "mL", ""])
    for ion, value in sorted(result.species.items()):
        writer.writerow(["species", display_species(ion), value, "mol/L", ""])
    for x, y in points:
        writer.writerow(["curve", "pH", y, "", x])
    return out.getvalue()
