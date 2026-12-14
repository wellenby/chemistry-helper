"""Solids admitted to the aqueous precipitation model with minteq.v4.dat.

Names and formulas match the database. Components are membership tests for
the stock inventory, not reaction coefficients. See docs/phases.md.
"""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class Phase:
    name: str
    formula: str
    components: tuple[str, ...]
    color: str | None  # Approximate sRGB, no leading '#'. None means unspecified.
    ru: str
    en: str


_WHITE = "F6F7F9"

PHASES: Final[tuple[Phase, ...]] = (
    # Hydroxides and silver(I) oxide. Do not equate fresh Cu(OH)2 with tenorite.
    Phase("Cu(OH)2", "Cu(OH)2", ("Cu(2)",), "58B9E6", "Гидроксид меди(II)", "Copper(II) hydroxide"),
    Phase("Fe(OH)2", "Fe(OH)2", ("Fe(2)",), "89B49B", "Гидроксид железа(II)", "Iron(II) hydroxide"),
    Phase("Ferrihydrite", "Fe(OH)3", ("Fe(3)",), "AC5835", "Гидроксид железа(III)", "Iron(III) hydroxide"),
    Phase("Al(OH)3(am)", "Al(OH)3", ("Al",), _WHITE, "Гидроксид алюминия", "Aluminum hydroxide"),
    Phase("Zn(OH)2(am)", "Zn(OH)2", ("Zn",), _WHITE, "Гидроксид цинка", "Zinc hydroxide"),
    Phase("Ni(OH)2", "Ni(OH)2", ("Ni",), "84C48A", "Гидроксид никеля(II)", "Nickel(II) hydroxide"),
    Phase("Co(OH)2", "Co(OH)2", ("Co(2)",), "E294AD", "Гидроксид кобальта(II)", "Cobalt(II) hydroxide"),
    Phase(
        "Pyrochroite", "Mn(OH)2", ("Mn(2)",), _WHITE, "Гидроксид марганца(II)", "Manganese(II) hydroxide"
    ),
    Phase("Brucite", "Mg(OH)2", ("Mg",), _WHITE, "Гидроксид магния", "Magnesium hydroxide"),
    Phase("Portlandite", "Ca(OH)2", ("Ca",), _WHITE, "Гидроксид кальция", "Calcium hydroxide"),
    Phase(
        "Ba(OH)2:8H2O",
        "Ba(OH)2:8H2O",
        ("Ba",),
        _WHITE,
        "Октагидрат гидроксида бария",
        "Barium hydroxide octahydrate",
    ),
    Phase("Ag2O", "Ag2O", ("Ag",), "6D4833", "Оксид серебра(I)", "Silver(I) oxide"),
    # Silver halides.
    Phase("Cerargyrite", "AgCl", ("Ag", "Cl"), _WHITE, "Хлорид серебра", "Silver chloride"),
    Phase("Bromyrite", "AgBr", ("Ag", "Br"), "F6EAC6", "Бромид серебра", "Silver bromide"),
    Phase("Iodyrite", "AgI", ("Ag", "I"), "F6DB67", "Иодид серебра", "Silver iodide"),
    # Sulfates. Use gypsum rather than anhydrite for water near room temperature.
    Phase("Gypsum", "CaSO4:2H2O", ("S(6)", "Ca"), _WHITE, "Гипс", "Gypsum"),
    Phase("Celestite", "SrSO4", ("S(6)", "Sr"), _WHITE, "Сульфат стронция", "Strontium sulfate"),
    Phase("Barite", "BaSO4", ("S(6)", "Ba"), _WHITE, "Сульфат бария", "Barium sulfate"),
    Phase("Ag2SO4", "Ag2SO4", ("S(6)", "Ag"), _WHITE, "Сульфат серебра", "Silver sulfate"),
    # Carbonates. Mg and Cu use a hydrate and a basic carbonate, respectively.
    Phase("Calcite", "CaCO3", ("Ca", "C(4)"), _WHITE, "Карбонат кальция", "Calcium carbonate"),
    Phase(
        "Nesquehonite",
        "MgCO3:3H2O",
        ("Mg", "C(4)"),
        _WHITE,
        "Тригидрат карбоната магния",
        "Magnesium carbonate trihydrate",
    ),
    Phase("Strontianite", "SrCO3", ("Sr", "C(4)"), _WHITE, "Карбонат стронция", "Strontium carbonate"),
    Phase("Witherite", "BaCO3", ("Ba", "C(4)"), _WHITE, "Карбонат бария", "Barium carbonate"),
    Phase("Smithsonite", "ZnCO3", ("Zn", "C(4)"), _WHITE, "Карбонат цинка", "Zinc carbonate"),
    Phase(
        "Malachite",
        "Cu2(OH)2CO3",
        ("Cu(2)", "C(4)"),
        "4EA77F",
        "Основной карбонат меди(II)",
        "Basic copper(II) carbonate",
    ),
    Phase("Siderite", "FeCO3", ("Fe(2)", "C(4)"), None, "Карбонат железа(II)", "Iron(II) carbonate"),
    Phase(
        "Rhodochrosite",
        "MnCO3",
        ("Mn(2)", "C(4)"),
        "EDBFC3",
        "Карбонат марганца(II)",
        "Manganese(II) carbonate",
    ),
    Phase("NiCO3", "NiCO3", ("Ni", "C(4)"), "B8D9A5", "Карбонат никеля(II)", "Nickel(II) carbonate"),
    Phase("CoCO3", "CoCO3", ("Co(2)", "C(4)"), "CE6884", "Карбонат кобальта(II)", "Cobalt(II) carbonate"),
    Phase("Ag2CO3", "Ag2CO3", ("Ag", "C(4)"), "F5F0D8", "Карбонат серебра", "Silver carbonate"),
    # Distinct phosphate stoichiometries can coexist. No redox or mixed-metal phases.
    Phase("Ag3PO4", "Ag3PO4", ("Ag", "P"), "E8CF3F", "Фосфат серебра", "Silver phosphate"),
    Phase(
        "Zn3(PO4)2:4H2O",
        "Zn3(PO4)2:4H2O",
        ("Zn", "P"),
        _WHITE,
        "Тетрагидрат фосфата цинка",
        "Zinc phosphate tetrahydrate",
    ),
    Phase(
        "Cu3(PO4)2:3H2O",
        "Cu3(PO4)2:3H2O",
        ("Cu(2)", "P"),
        "68B4D1",
        "Тригидрат фосфата меди(II)",
        "Copper(II) phosphate trihydrate",
    ),
    Phase(
        "Vivianite",
        "Fe3(PO4)2:8H2O",
        ("Fe(2)", "P"),
        "E1EDE3",
        "Октагидрат фосфата железа(II)",
        "Iron(II) phosphate octahydrate",
    ),
    Phase(
        "Strengite",
        "FePO4:2H2O",
        ("Fe(3)", "P"),
        None,
        "Дигидрат фосфата железа(III)",
        "Iron(III) phosphate dihydrate",
    ),
    Phase("Ni3(PO4)2", "Ni3(PO4)2", ("Ni", "P"), None, "Фосфат никеля(II)", "Nickel(II) phosphate"),
    Phase(
        "Co3(PO4)2", "Co3(PO4)2", ("Co(2)", "P"), "9372B3", "Фосфат кобальта(II)", "Cobalt(II) phosphate"
    ),
    Phase(
        "CoHPO4",
        "CoHPO4",
        ("Co(2)", "P"),
        None,
        "Гидрофосфат кобальта(II)",
        "Cobalt(II) hydrogen phosphate",
    ),
    Phase(
        "Mn3(PO4)2", "Mn3(PO4)2", ("Mn(2)", "P"), "F5E9EC", "Фосфат марганца(II)", "Manganese(II) phosphate"
    ),
    Phase(
        "MnHPO4",
        "MnHPO4",
        ("Mn(2)", "P"),
        None,
        "Гидрофосфат марганца(II)",
        "Manganese(II) hydrogen phosphate",
    ),
    Phase("Mg3(PO4)2", "Mg3(PO4)2", ("Mg", "P"), _WHITE, "Фосфат магния", "Magnesium phosphate"),
    Phase(
        "MgHPO4:3H2O",
        "MgHPO4:3H2O",
        ("Mg", "P"),
        _WHITE,
        "Тригидрат гидрофосфата магния",
        "Magnesium hydrogen phosphate trihydrate",
    ),
    Phase(
        "CaHPO4:2H2O",
        "CaHPO4:2H2O",
        ("Ca", "P"),
        _WHITE,
        "Дигидрат гидрофосфата кальция",
        "Calcium hydrogen phosphate dihydrate",
    ),
    Phase("Hydroxylapatite", "Ca5(PO4)3OH", ("Ca", "P"), _WHITE, "Гидроксиапатит", "Hydroxyapatite"),
    Phase("SrHPO4", "SrHPO4", ("Sr", "P"), None, "Гидрофосфат стронция", "Strontium hydrogen phosphate"),
    Phase("BaHPO4", "BaHPO4", ("Ba", "P"), _WHITE, "Гидрофосфат бария", "Barium hydrogen phosphate"),
)
