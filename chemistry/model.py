"""Offline lookups and an ideal-solution pH model. No dependency on GTK."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache

from .english_data import EN_DATA, EN_NAMES
from .i18n import en, tr
from .reagents import REAGENTS, Reagent
from .salts import SALTS, Salt

Substance = Reagent | Salt
CATALOG = {item.key: item for item in (*REAGENTS, *SALTS)}
TITLES = {
    "mix": "Смешивание",
    "calc": "Расчёты",
    "acid": "Кислоты",
    "base": "Основания",
    "color": "Цвет солей",
    "heat": "Нагревание",
    "sol": "Растворимость",
    "saved": "Избранное",
}
SOLUBILITY = {
    "soluble": "Растворимая",
    "slight": "Малорастворимая",
    "insoluble": "Практически нерастворимая",
}
CONCENTRATIONS = (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7)
BANDS = {"acid": ((0, 2), (2, 4), (4, 6), (6, 7)), "base": ((7, 8), (8, 10), (10, 12), (12, 14))}
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
PLAIN = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
ALIASES = {
    "hydrochloric": "хлороводородная",
    "phosphoric": "фосфорная",
    "acetic": "этановая",
    "formic": "метановая",
    "propionic": "пропановая",
    "ammonia": "нашатырный спирт",
    "sodium-hydroxide": "едкий натр каустическая сода",
    "potassium-hydroxide": "едкое кали",
    "calcium-hydroxide": "гашёная известь",
    "copper-sulfate-pentahydrate": "сульфат меди II пентагидрат",
    "iron-sulfate-heptahydrate": "сульфат железа II гептагидрат",
    "malachite": "основной карбонат меди",
    "sodium-bicarbonate": "пищевая сода",
    "sodium-chloride": "поваренная соль",
    "potassium-permanganate": "марганцовка",
    "calcium-sulfate-dihydrate": "сульфат кальция дигидрат",
    "magnesium-sulfate-heptahydrate": "английская соль",
    "potassium-nitrate": "калийная селитра",
    "sodium-carbonate": "кальцинированная сода",
    "calcium-carbonate": "мел",
}


def pretty(formula: str) -> str:
    """Leave coefficients in hydrates unaltered, e.g. CuSO₄·5H₂O."""
    return re.sub(r"(?<=[a-zA-Z)])\d+", lambda m: m[0].translate(SUB), formula)


def normalized(text: str) -> str:
    return re.sub(r"[\s.·*⋅,()–-]", "", text.translate(PLAIN).casefold().replace("ё", "е"))


def search(query: str, items=None) -> list[Substance]:
    """Search formulas and both languages, then sort ties by the displayed name."""
    if items is None:
        items = CATALOG.values()
    english = en()

    def display_order(item):
        return (EN_NAMES.get(item.key, item.name) if english else item.name).casefold()

    query = normalized(query)
    if not query:
        return sorted(items, key=display_order)
    matches = []
    for item in items:
        alias = ALIASES.get(item.key, "")
        name = EN_NAMES.get(item.key, "")
        terms = (
            item.formula,
            item.name,
            name,
            name.replace("(II)", ""),
            alias,
            *EN_DATA.get(alias, "").split(","),
        )
        fields = [normalized(term) for term in terms if term]
        if any(query in field for field in fields):
            rank = 0 if query in fields else 1 if any(s.startswith(query) for s in fields) else 2
            matches.append((rank, item))
    matches.sort(key=lambda t: (t[0], display_order(t[1])))
    return [m[1] for m in matches]


def concentration_label(c: float) -> str:
    return "10" + str(round(math.log10(c))).translate(SUP) + tr(" моль/л")


def num(value: float, places: int = 2) -> str:
    text = f"{value:.{places}f}"
    return text if en() else text.replace(".", ",")


def ph(item: Reagent, concentration: float) -> float:
    """Charge balance in water at 25 °C. See docs/reagents.md.

    For bases solve for OH- instead of H+. Weights for successive forms
    are proportional to 1, K1/x, K1*K2/x², ... . A fully dissociated
    first stage contributes a fixed charge, as do soluble hydroxides.
    """
    # Validate before cache lookup: True and 1.0 compare equal and have
    # identical hashes. Bounds also reject NaN and arbitrary-size integers.
    if type(concentration) not in (int, float) or not 0 < concentration <= 1:
        raise ValueError(tr("Концентрация должна быть в интервале (0, 1] моль/л"))
    if not isinstance(item, Reagent):
        raise ValueError(tr("Неполные данные о ступенях диссоциации"))
    return _ph(item, concentration)


@lru_cache(maxsize=256)
def _ph(item: Reagent, concentration: float) -> float:
    constants = item.steps if item.strong else (item.pk, *item.steps)
    fixed = item.count - len(constants)
    expected_fixed = (1 if item.kind == "acid" else item.count) if item.strong else 0
    if (
        fixed != expected_fixed
        or item.strong != (item.pk is None)
        or any(pk is None or not math.isfinite(pk) for pk in constants)
    ):
        raise ValueError(tr("Неполные данные о ступенях диссоциации"))
    ks = tuple(10.0**-pk for pk in constants)
    low, high = 1e-7, concentration * item.count + 1e-7
    for _ in range(64):
        x = (low + high) / 2
        total = weight = 1.0
        charge = 0.0
        for i, k in enumerate(ks, start=1):
            weight *= k / x
            total += weight
            charge += i * weight
        if x - 1e-14 / x < concentration * (fixed + charge / total):
            low = x
        else:
            high = x
    exponent = -math.log10((low + high) / 2)
    return exponent if item.kind == "acid" else 14.0 - exponent


@dataclass(frozen=True, slots=True)
class Criteria:
    count: int | None = None
    strong: bool | None = None
    band: tuple[int, int] | None = None
    concentration: float = 1e-3
    solid: str | None = None
    solution: str | None = None
    heated: str | None = None
    solubility: str | None = None
    changed: bool | None = None


def select(section: str, filters: Criteria) -> list[Substance]:
    if section in BANDS:
        result = []
        for obj in REAGENTS:
            if obj.kind != section or filters.count not in (None, obj.count):
                continue
            if filters.strong is not None and filters.strong != obj.strong:
                continue
            if filters.band:
                lo, hi = filters.band
                if not lo <= round(ph(obj, filters.concentration), 2) <= hi:
                    continue
            result.append(obj)
        return result
    if section not in ("color", "heat", "sol"):
        raise ValueError(tr("Неизвестный раздел"))
    return [
        s
        for s in SALTS
        if (section != "heat" or s.heated is not None)
        and filters.solid in (None, s.solid)
        and filters.solution in (None, s.solution or "—")
        and filters.solubility in (None, s.solubility)
        and filters.heated in (None, s.heated)
        and (filters.changed is None or (s.heated is not None and filters.changed == (s.solid != s.heated)))
    ]


INITIAL = {"acid": Criteria(3, False, (4, 6), 1e-5), "base": Criteria(1, False, (10, 12), 1e-3)}
