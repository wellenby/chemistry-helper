"""Illustrative dissolved-phase colors, not computed spectra. See docs/colors.md."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Tone:
    hex: str
    ru: str
    en: str
    uncertain: bool = False


_CLEAR = Tone("e0effa", "Бесцветный", "Colorless")
_UNKNOWN = Tone(_CLEAR.hex, "Не определён", "Unknown", True)
# Only explicitly reviewed stock components are assumed to lack visible color.
_NEUTRAL = frozenset(
    "Na K Li Mg Ca Sr Ba Zn Al Ag N(-3) N(5) Cl Br I S(6) C(4) P B "
    "Acetate Formate Benzoate Citrate Tartarate Propionate Salicylate Phthalate "
    "Glycine Glutamate Edta Butyrate Isobutyrate Valerate Isovalerate Methylamine "
    "Dimethylamine Trimethylamine Diethylamine Propylamine Isopropylamine "
    "Ethylenediamine Butylamine".split()
)


@dataclass(frozen=True, slots=True)
class _Tint:
    color: Tone
    weight: float  # Relative display emphasis, not an extinction coefficient.


_BLUE = _Tint(Tone("2697ed", "Голубой", "Blue"), 1.0)
_PINK = _Tint(Tone("ef729c", "Розовый", "Pink"), 0.9)
_GREEN = _Tint(Tone("42ac6c", "Зелёный", "Green"), 0.85)
_ROSE = _Tint(Tone("f8c5d3", "Бледно-розовый", "Pale pink"), 0.045)
_PALE_GREEN = _Tint(Tone("86c59b", "Бледно-зелёный", "Pale green"), 0.35)
_LILAC = _Tint(Tone("cebde3", "Бледно-лиловый", "Pale violet"), 0.10)
_YELLOW = _Tint(Tone("efad33", "Жёлтый", "Yellow"), 3.0)
_VIOLET = _Tint(Tone("844fc7", "Фиолетовый", "Violet"), 1.6)
_SALICYLATE = _Tint(_VIOLET.color, 14.0)
_DEEP_BLUE = _Tint(Tone("234bd6", "Синий", "Deep blue"), 1.8)
_TEAL = _Tint(Tone("2dadac", "Сине-зелёный", "Blue-green"), 1.1)
_LIME = _Tint(Tone("b1be47", "Жёлто-зелёный", "Yellow-green"), 1.2)

# First group is the fallback when the caller only has dissolved totals.
# Sulfate and nitrate pairs share the appearance of the corresponding solution.
_RULES = {
    "Cu(2)": (
        (_BLUE, ("Cu+2", "CuSO4", "CuNO3+", "Cu(NO3)2", "Cu(Acetate)+", "Cu(Acetate)2", "Cu(Acetate)3-")),
        (_TEAL, ("CuCl+", "CuCl2")),
        (_LIME, ("CuCl3-", "CuCl4-2")),
        (_DEEP_BLUE, ("Cu(Edta)-2",)),
    ),
    "Ni": (
        (
            _GREEN,
            (
                "Ni+2",
                "NiSO4",
                "Ni(SO4)2-2",
                "NiNO3+",
                "NiCl+",
                "NiCl2",
                "NiBr+",
                "Ni(Acetate)+",
                "Ni(Acetate)2",
            ),
        ),
        (_TEAL, ("Ni(Ethylenediamine)+2",)),
        (_DEEP_BLUE, ("Ni(Ethylenediamine)2+2", "Ni(Edta)-2")),
        (_VIOLET, ("Ni(Ethylenediamine)3+2",)),
    ),
    "Co(2)": ((_PINK, ("Co+2", "CoSO4", "CoCl+", "CoNO3+", "Co(NO3)2", "Co(Acetate)+", "Co(Acetate)2")),),
    "Mn(2)": ((_ROSE, ("Mn+2", "MnSO4", "MnCl+", "MnCl2", "MnCl3-", "MnNO3+", "Mn(NO3)2")),),
    "Fe(2)": ((_PALE_GREEN, ("Fe+2", "FeSO4")),),
    "Fe(3)": (
        (_YELLOW, ("FeOH+2", "Fe(OH)2+", "Fe2(OH)2+4", "Fe3(OH)4+5", "FeCl+2", "FeCl2+", "FeCl3")),
        (_LILAC, ("Fe+3",)),
        (_SALICYLATE, ("Fe(Salicylate)+",)),
    ),
}
_METAL_COUNT = {"Fe2(OH)2+4": 2, "Fe3(OH)4+5": 3}
_FLOOR = 1e-5  # Rendering cutoff only.
_BASE = bytes.fromhex(_CLEAR.hex)


def _canonical(name: str) -> str:
    """Accept Cu++ and Cu+2 without confusing FeCl2+ with FeCl+2."""
    if not name.endswith(("++", "--")):
        return name
    base = name.rstrip(name[-1])
    return base + name[-1] + str(len(name) - len(base))


def tone(totals: dict[str, float], species: dict[str, float]) -> Tone:
    """Estimate a color from dissolved molalities after phase equilibration.

    Totals constrain the metal budget. Species subdivide that budget and never
    add to it. An unknown tone uses a neutral fill and an explicit text label.
    """
    for mapping in (totals, species):
        for name, value in mapping.items():
            if (
                not isinstance(name, str)
                or not name
                or type(value) not in (int, float)
                or not 0 <= value <= 1e6
                or not math.isfinite(value)
            ):
                raise ValueError("Invalid molality or component name")
    if any(k not in _NEUTRAL and k not in _RULES and v > 1e-14 for k, v in totals.items()):
        return _UNKNOWN

    amounts: dict[str, float] = {}
    for key, value in species.items():
        name = _canonical(key)
        if name in amounts and amounts[name] != value:
            return _UNKNOWN
        amounts[name] = value

    contributions: dict[Tone, float] = {}
    unknown = 0.0
    # Incomplete higher ammines can affect the dissolved metal balance itself.
    # NH4+ alone does not establish that there is excess free NH3.
    uncertain = amounts.get("NH3", 0.0) > _FLOOR and any(
        totals.get(k, 0.0) > 1e-14 for k in ("Cu(2)", "Co(2)", "Ni")
    )
    for metal, groups in _RULES.items():
        total = totals.get(metal, 0.0)
        if total <= 1e-14:
            continue
        resolved = 0.0
        for tint, names in groups:
            level = sum(amounts.get(k, 0.0) * _METAL_COUNT.get(k, 1) for k in names)
            if not species and tint == groups[0][0]:
                level = total
                uncertain = True
            if level:
                resolved += level
                key = tint.color
                contributions[key] = contributions.get(key, 0.0) + level * tint.weight
        if resolved > total * 1.001 + 1e-13:
            return _UNKNOWN
        # Unclassified complexes include incomplete ammine series in MINTEQ.
        # Scale the unresolved part of a faintly colored metal consistently
        # with its baseline. A small Mn complex fraction must not hide Mn(II).
        unknown += max(0.0, total - resolved) * min(1.0, groups[0][0].weight)

    strength = sum(contributions.values())
    if unknown > _FLOOR and unknown >= strength:
        return _UNKNOWN
    if strength <= _FLOOR:
        return Tone(_CLEAR.hex, _CLEAR.ru, _CLEAR.en, uncertain)

    # Smooth bounded interpolation. The thresholds are UI choices, not limits
    # of detection. Only liquid components contribute to the liquid swatch.
    opacity = math.sqrt((strength - _FLOOR) / (strength + 0.018))
    rgb = [0.0, 0.0, 0.0]
    for color, level in contributions.items():
        for j, channel in enumerate(bytes.fromhex(color.hex)):
            rgb[j] += level * channel / strength
    fill = bytes(round(a + opacity * (b - a)) for a, b in zip(_BASE, rgb, strict=True)).hex()
    if fill == _CLEAR.hex:
        return Tone(_CLEAR.hex, _CLEAR.ru, _CLEAR.en, uncertain)
    main = max(contributions, key=contributions.__getitem__)
    uncertain |= unknown > 0.05 * strength
    if contributions[main] < 0.78 * strength:
        return Tone(fill, "Смешанный", "Mixed", True)
    return Tone(fill, main.ru, main.en, uncertain)
