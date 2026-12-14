"""Balanced net ionic equations keyed by PHREEQC phase identifier.

These are equivalent precipitation reactions in the chosen ionic basis. They
do not assert which aqueous species dominate at the calculated pH.
"""

from typing import Final

_EQUATIONS: Final[dict[str, str]] = {
    # Hydroxides and silver(I) oxide
    "Cu(OH)2": "Cu²⁺ + 2 OH⁻ ⇌ Cu(OH)₂↓",
    "Fe(OH)2": "Fe²⁺ + 2 OH⁻ ⇌ Fe(OH)₂↓",
    "Ferrihydrite": "Fe³⁺ + 3 OH⁻ ⇌ Fe(OH)₃↓",
    "Al(OH)3(am)": "Al³⁺ + 3 OH⁻ ⇌ Al(OH)₃↓",
    "Zn(OH)2(am)": "Zn²⁺ + 2 OH⁻ ⇌ Zn(OH)₂↓",
    "Ni(OH)2": "Ni²⁺ + 2 OH⁻ ⇌ Ni(OH)₂↓",
    "Co(OH)2": "Co²⁺ + 2 OH⁻ ⇌ Co(OH)₂↓",
    "Pyrochroite": "Mn²⁺ + 2 OH⁻ ⇌ Mn(OH)₂↓",
    "Brucite": "Mg²⁺ + 2 OH⁻ ⇌ Mg(OH)₂↓",
    "Portlandite": "Ca²⁺ + 2 OH⁻ ⇌ Ca(OH)₂↓",
    "Ba(OH)2:8H2O": "Ba²⁺ + 2 OH⁻ + 8 H₂O ⇌ Ba(OH)₂·8H₂O↓",
    "Ag2O": "2 Ag⁺ + 2 OH⁻ ⇌ Ag₂O↓ + H₂O",
    # Silver halides
    "Cerargyrite": "Ag⁺ + Cl⁻ ⇌ AgCl↓",
    "Bromyrite": "Ag⁺ + Br⁻ ⇌ AgBr↓",
    "Iodyrite": "Ag⁺ + I⁻ ⇌ AgI↓",
    # Sulfates
    "Gypsum": "Ca²⁺ + SO₄²⁻ + 2 H₂O ⇌ CaSO₄·2H₂O↓",
    "Celestite": "Sr²⁺ + SO₄²⁻ ⇌ SrSO₄↓",
    "Barite": "Ba²⁺ + SO₄²⁻ ⇌ BaSO₄↓",
    "Ag2SO4": "2 Ag⁺ + SO₄²⁻ ⇌ Ag₂SO₄↓",
    # Carbonates
    "Calcite": "Ca²⁺ + CO₃²⁻ ⇌ CaCO₃↓",
    "Nesquehonite": "Mg²⁺ + CO₃²⁻ + 3 H₂O ⇌ MgCO₃·3H₂O↓",
    "Strontianite": "Sr²⁺ + CO₃²⁻ ⇌ SrCO₃↓",
    "Witherite": "Ba²⁺ + CO₃²⁻ ⇌ BaCO₃↓",
    "Smithsonite": "Zn²⁺ + CO₃²⁻ ⇌ ZnCO₃↓",
    "Malachite": "2 Cu²⁺ + 2 OH⁻ + CO₃²⁻ ⇌ Cu₂(OH)₂CO₃↓",
    "Siderite": "Fe²⁺ + CO₃²⁻ ⇌ FeCO₃↓",
    "Rhodochrosite": "Mn²⁺ + CO₃²⁻ ⇌ MnCO₃↓",
    "NiCO3": "Ni²⁺ + CO₃²⁻ ⇌ NiCO₃↓",
    "CoCO3": "Co²⁺ + CO₃²⁻ ⇌ CoCO₃↓",
    "Ag2CO3": "2 Ag⁺ + CO₃²⁻ ⇌ Ag₂CO₃↓",
    # Phosphates and hydrogen phosphates
    "Ag3PO4": "3 Ag⁺ + PO₄³⁻ ⇌ Ag₃PO₄↓",
    "Zn3(PO4)2:4H2O": "3 Zn²⁺ + 2 PO₄³⁻ + 4 H₂O ⇌ Zn₃(PO₄)₂·4H₂O↓",
    "Cu3(PO4)2:3H2O": "3 Cu²⁺ + 2 PO₄³⁻ + 3 H₂O ⇌ Cu₃(PO₄)₂·3H₂O↓",
    "Vivianite": "3 Fe²⁺ + 2 PO₄³⁻ + 8 H₂O ⇌ Fe₃(PO₄)₂·8H₂O↓",
    "Strengite": "Fe³⁺ + PO₄³⁻ + 2 H₂O ⇌ FePO₄·2H₂O↓",
    "Ni3(PO4)2": "3 Ni²⁺ + 2 PO₄³⁻ ⇌ Ni₃(PO₄)₂↓",
    "Co3(PO4)2": "3 Co²⁺ + 2 PO₄³⁻ ⇌ Co₃(PO₄)₂↓",
    "CoHPO4": "Co²⁺ + HPO₄²⁻ ⇌ CoHPO₄↓",
    "Mn3(PO4)2": "3 Mn²⁺ + 2 PO₄³⁻ ⇌ Mn₃(PO₄)₂↓",
    "MnHPO4": "Mn²⁺ + HPO₄²⁻ ⇌ MnHPO₄↓",
    "Mg3(PO4)2": "3 Mg²⁺ + 2 PO₄³⁻ ⇌ Mg₃(PO₄)₂↓",
    "MgHPO4:3H2O": "Mg²⁺ + HPO₄²⁻ + 3 H₂O ⇌ MgHPO₄·3H₂O↓",
    "CaHPO4:2H2O": "Ca²⁺ + HPO₄²⁻ + 2 H₂O ⇌ CaHPO₄·2H₂O↓",
    "Hydroxylapatite": "5 Ca²⁺ + 3 PO₄³⁻ + OH⁻ ⇌ Ca₅(PO₄)₃OH↓",
    "SrHPO4": "Sr²⁺ + HPO₄²⁻ ⇌ SrHPO₄↓",
    "BaHPO4": "Ba²⁺ + HPO₄²⁻ ⇌ BaHPO₄↓",
    # CO2* denotes the dissolved carbon dioxide pool.
    "CO2(g)": "CO₂* ⇌ CO₂↑",
}


def phase_equation(name: str) -> str:
    """Return a display equation for a supported phase, or raise KeyError."""
    return _EQUATIONS[name]
