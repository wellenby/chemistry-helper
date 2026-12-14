"""Offline molar masses, purity correction and single-solute dilution."""

import math
import re
from decimal import Decimal

from .i18n import tr

# CIAAW, Abridged Standard Atomic Weights 2024. Omit entries without a value.
_WEIGHTS = {
    "H": 1.0080,
    "He": 4.0026,
    "Li": 6.94,
    "Be": 9.0122,
    "B": 10.81,
    "C": 12.011,
    "N": 14.007,
    "O": 15.999,
    "F": 18.998,
    "Ne": 20.180,
    "Na": 22.990,
    "Mg": 24.305,
    "Al": 26.982,
    "Si": 28.085,
    "P": 30.974,
    "S": 32.06,
    "Cl": 35.45,
    "Ar": 39.95,
    "K": 39.098,
    "Ca": 40.078,
    "Sc": 44.956,
    "Ti": 47.867,
    "V": 50.942,
    "Cr": 51.996,
    "Mn": 54.938,
    "Fe": 55.845,
    "Co": 58.933,
    "Ni": 58.693,
    "Cu": 63.546,
    "Zn": 65.38,
    "Ga": 69.723,
    "Ge": 72.630,
    "As": 74.922,
    "Se": 78.971,
    "Br": 79.904,
    "Kr": 83.798,
    "Rb": 85.468,
    "Sr": 87.62,
    "Y": 88.906,
    "Zr": 91.222,
    "Nb": 92.906,
    "Mo": 95.95,
    "Ru": 101.07,
    "Rh": 102.91,
    "Pd": 106.42,
    "Ag": 107.87,
    "Cd": 112.41,
    "In": 114.82,
    "Sn": 118.71,
    "Sb": 121.76,
    "Te": 127.60,
    "I": 126.90,
    "Xe": 131.29,
    "Cs": 132.91,
    "Ba": 137.33,
    "La": 138.91,
    "Ce": 140.12,
    "Pr": 140.91,
    "Nd": 144.24,
    "Sm": 150.36,
    "Eu": 151.96,
    "Gd": 157.25,
    "Tb": 158.93,
    "Dy": 162.50,
    "Ho": 164.93,
    "Er": 167.26,
    "Tm": 168.93,
    "Yb": 173.05,
    "Lu": 174.97,
    "Hf": 178.49,
    "Ta": 180.95,
    "W": 183.84,
    "Re": 186.21,
    "Os": 190.23,
    "Ir": 192.22,
    "Pt": 195.08,
    "Au": 196.97,
    "Hg": 200.59,
    "Tl": 204.38,
    "Pb": 207.2,
    "Bi": 208.98,
    "Th": 232.04,
    "Pa": 231.04,
    "U": 238.03,
}
_ASCII = str.maketrans("₀₁₂₃₄₅₆₇₈₉·⋅", "0123456789..")
_TOKEN = re.compile(r"[A-Z][a-z]?|[0-9]+|[()]")
_HYDRATE = re.compile(r"([1-9][0-9]{0,3})?H2O")


def molar_mass(formula: str) -> float:
    """Return g/mol for a neutral formula with simple groups and optional water."""
    if not isinstance(formula, str) or not 1 <= len(formula) <= 128:
        raise ValueError(tr("Длина формулы должна быть от 1 до 128 символов."))
    core, dot, water = formula.translate(_ASCII).partition(".")
    tokens = _TOKEN.findall(core)
    if not tokens or "".join(tokens) != core:
        raise ValueError(tr("Проверьте символы в формуле и регистр букв."))
    parts = []
    group = None
    pos = 0
    while pos < len(tokens):
        token = tokens[pos]
        pos += 1
        if token == "(":
            if group is not None:
                raise ValueError(tr("Вложенные скобки не поддерживаются."))
            group = []
            continue
        if token == ")":
            if not group:
                raise ValueError(tr("Лишняя скобка или пустая группа."))
            mass = math.fsum(group)
            group = None
        elif token in _WEIGHTS:
            mass = _WEIGHTS[token]
        elif token.isdigit():
            raise ValueError(tr("Индекс допустим только после элемента или группы."))
        else:
            raise ValueError(tr("Нет стандартной атомной массы для «{0}».", token))
        if pos < len(tokens) and tokens[pos].isdigit():
            index = tokens[pos]
            if index.startswith("0") or len(index) > 4:
                raise ValueError(tr("Укажите целый индекс от 1 до 9999 без ведущих нулей."))
            mass *= int(index)
            pos += 1
        (group if group is not None else parts).append(mass)
    if group is not None:
        raise ValueError(tr("Не хватает закрывающей скобки."))
    if dot:
        match = _HYDRATE.fullmatch(water)
        if not match:
            raise ValueError(tr("Для кристаллогидрата укажите воду в виде ·H₂O или ·5H₂O."))
        parts.append(int(match[1] or "1") * (2 * _WEIGHTS["H"] + _WEIGHTS["O"]))
    return math.fsum(parts)


def _quantity(value: float, limit: int, name: str, unit: str) -> Decimal:
    # Validate before converting, including arbitrarily large integers and NaN.
    if type(value) not in (int, float) or not 0 < value <= limit:
        raise ValueError(tr("{0} должна быть больше 0 и не превышать {1} {2}.", tr(name), limit, tr(unit)))
    return Decimal(str(value))


def _volume(value: float) -> Decimal:
    if type(value) not in (int, float) or not 0 < value <= 1_000_000:
        raise ValueError(tr("Конечный объём должен быть больше 0 и не превышать 1 000 000 мл."))
    return Decimal(str(value))


def _result(value: Decimal) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(tr("Результат выходит за пределы числового диапазона."))
    return number


def weighed_mass(
    formula: str, concentration: float, volume_ml: float, purity_percent: float = 100.0
) -> float:
    """Return the theoretical sample mass in g, correcting for mass purity."""
    c = _quantity(concentration, 20, "Концентрация", "моль/л")
    v = _volume(volume_ml)
    purity = _quantity(purity_percent, 100, "Чистота", "%")
    mass = Decimal(str(molar_mass(formula)))
    return _result(c * (v / 1000) * mass / (purity / 100))


def dilution_ml(stock: float, target: float, volume_ml: float) -> float:
    """Return stock volume in mL, given molarities and final volume in mL."""
    c1 = _quantity(stock, 20, "Исходная концентрация", "моль/л")
    c2 = _quantity(target, 20, "Конечная концентрация", "моль/л")
    v = _volume(volume_ml)
    if c2 > c1:
        raise ValueError(tr("При разбавлении конечная концентрация не может превышать исходную."))
    return _result(v * c2 / c1)


def assay(c, volume, sample, n_sample, n_titrant):
    if any(type(x) not in (float, int) for x in (c, volume, sample, n_sample, n_titrant)):
        raise ValueError(tr("Нужны числовые концентрации, объёмы и коэффициенты."))
    if not 0 < c <= 20 or not 0 < volume <= 1e6 or not 0 < sample <= 1e6:
        raise ValueError(tr("Нужны положительные объёмы до 10⁶ мл и концентрация до 20 моль/л."))
    if not all(1 <= n <= 100 and int(n) == n for n in (n_sample, n_titrant)):
        raise ValueError(tr("Введите целые коэффициенты уравнения от 1 до 100."))
    c2, v2, v1, n1, n2 = (Decimal(str(x)) for x in (c, volume, sample, n_sample, n_titrant))
    return _result(c2 * v2 * n1 / (v1 * n2))
