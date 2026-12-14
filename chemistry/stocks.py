"""Analytical composition of specified, already aqueous stocks for MINTEQ v4.

Keys in components are PHREEQC master components, not free ions. Concentrations
are expressed per formula unit. Water of hydration changes the molar mass only.
"""

from dataclasses import dataclass
from math import gcd


@dataclass(frozen=True, slots=True)
class Stock:
    key: str
    formula: str
    ru: str
    en: str
    components: dict[str, int]
    kind: str


STOCK_MAP: dict[str, Stock] = {}


def _add(key, formula, ru, en, components, kind="salt"):
    if key in STOCK_MAP:
        raise ValueError(f"Duplicate stock key: {key}")
    STOCK_MAP[key] = Stock(key, formula, ru, en, dict(components), kind)


_add("water", "H2O", "Вода", "Water", {}, "other")

# Master component names include MINTEQ's historical spelling "Tartarate".
for _key, _formula, _ru, _en, _master in (
    ("hydrochloric", "HCl", "Соляная кислота", "Hydrochloric acid", "Cl"),
    ("nitric", "HNO3", "Азотная кислота", "Nitric acid", "N(5)"),
    ("sulfuric", "H2SO4", "Серная кислота", "Sulfuric acid", "S(6)"),
    ("phosphoric", "H3PO4", "Ортофосфорная кислота", "Phosphoric acid", "P"),
    ("boric", "H3BO3", "Борная кислота", "Boric acid", "B"),
    ("hydrobromic", "HBr", "Бромоводородная кислота", "Hydrobromic acid", "Br"),
    ("hydroiodic", "HI", "Иодоводородная кислота", "Hydroiodic acid", "I"),
    ("formic", "HCOOH", "Муравьиная кислота", "Formic acid", "Formate"),
    ("acetic", "CH3COOH", "Уксусная кислота", "Acetic acid", "Acetate"),
    ("propionic", "C2H5COOH", "Пропионовая кислота", "Propionic acid", "Propionate"),
    ("butyric", "CH3CH2CH2COOH", "Масляная кислота", "Butyric acid", "Butyrate"),
    ("isobutyric", "(CH3)2CHCOOH", "Изомасляная кислота", "Isobutyric acid", "Isobutyrate"),
    ("valeric", "CH3(CH2)3COOH", "Валериановая кислота", "Valeric acid", "Valerate"),
    ("isovaleric", "(CH3)2CHCH2COOH", "Изовалериановая кислота", "Isovaleric acid", "Isovalerate"),
    ("citric", "C6H8O7", "Лимонная кислота", "Citric acid", "Citrate"),
    ("tartaric", "C4H6O6", "D-винная кислота", "D-Tartaric acid", "Tartarate"),
    ("benzoic", "C6H5COOH", "Бензойная кислота", "Benzoic acid", "Benzoate"),
    ("salicylic", "C7H6O3", "Салициловая кислота", "Salicylic acid", "Salicylate"),
    ("phthalic", "C6H4(COOH)2", "Фталевая кислота", "Phthalic acid", "Phthalate"),
    ("glutamic", "C5H9NO4", "L-глутаминовая кислота", "L-Glutamic acid", "Glutamate"),
    ("edta", "C10H16N2O8", "Этилендиаминтетрауксусная кислота", "Ethylenediaminetetraacetic acid", "Edta"),
):
    _add(_key, _formula, _ru, _en, {_master: 1}, "acid")

for _key, _formula, _ru, _en, _master in (
    ("sodium-hydroxide", "NaOH", "Гидроксид натрия", "Sodium hydroxide", "Na"),
    ("potassium-hydroxide", "KOH", "Гидроксид калия", "Potassium hydroxide", "K"),
    ("lithium-hydroxide", "LiOH", "Гидроксид лития", "Lithium hydroxide", "Li"),
    ("calcium-hydroxide", "Ca(OH)2", "Гидроксид кальция", "Calcium hydroxide", "Ca"),
    ("strontium-hydroxide", "Sr(OH)2", "Гидроксид стронция", "Strontium hydroxide", "Sr"),
    ("ammonia", "NH3", "Аммиак", "Ammonia", "N(-3)"),
    ("methylamine", "CH3NH2", "Метиламин", "Methylamine", "Methylamine"),
    ("dimethylamine", "(CH3)2NH", "Диметиламин", "Dimethylamine", "Dimethylamine"),
    ("trimethylamine", "(CH3)3N", "Триметиламин", "Trimethylamine", "Trimethylamine"),
    ("diethylamine", "(C2H5)2NH", "Диэтиламин", "Diethylamine", "Diethylamine"),
    ("propylamine", "CH3CH2CH2NH2", "Пропан-1-амин", "Propan-1-amine", "Propylamine"),
    ("isopropylamine", "(CH3)2CHNH2", "Пропан-2-амин", "Propan-2-amine", "Isopropylamine"),
    ("butylamine", "CH3(CH2)3NH2", "Бутан-1-амин", "Butan-1-amine", "Butylamine"),
    ("ethylenediamine", "C2H8N2", "Этилендиамин", "Ethylenediamine", "Ethylenediamine"),
):
    _add(_key, _formula, _ru, _en, {_master: 1}, "base")

_add("glycine", "C2H5NO2", "Глицин", "Glycine", {"Glycine": 1}, "other")
_add(
    "carbon-dioxide",
    "CO2",
    "Растворённый диоксид углерода",
    "Dissolved carbon dioxide",
    {"C(4)": 1},
    "other",
)

# Symbol, ionic charge, slug, Russian genitive, English name, master component.
_CATIONS = {
    "Li": ("Li", 1, "lithium", "лития", "Lithium", "Li"),
    "Na": ("Na", 1, "sodium", "натрия", "Sodium", "Na"),
    "K": ("K", 1, "potassium", "калия", "Potassium", "K"),
    "NH4": ("NH4", 1, "ammonium", "аммония", "Ammonium", "N(-3)"),
    "Mg": ("Mg", 2, "magnesium", "магния", "Magnesium", "Mg"),
    "Ca": ("Ca", 2, "calcium", "кальция", "Calcium", "Ca"),
    "Sr": ("Sr", 2, "strontium", "стронция", "Strontium", "Sr"),
    "Ba": ("Ba", 2, "barium", "бария", "Barium", "Ba"),
    "Al": ("Al", 3, "aluminum", "алюминия", "Aluminum", "Al"),
    "Zn": ("Zn", 2, "zinc", "цинка", "Zinc", "Zn"),
    "Mn": ("Mn", 2, "manganese", "марганца(II)", "Manganese(II)", "Mn(2)"),
    "Fe": ("Fe", 2, "iron", "железа(II)", "Iron(II)", "Fe(2)"),
    "Fe3": ("Fe", 3, "iron-iii", "железа(III)", "Iron(III)", "Fe(3)"),
    "Co": ("Co", 2, "cobalt", "кобальта(II)", "Cobalt(II)", "Co(2)"),
    "Ni": ("Ni", 2, "nickel", "никеля(II)", "Nickel(II)", "Ni"),
    "Cu": ("Cu", 2, "copper", "меди(II)", "Copper(II)", "Cu(2)"),
    "Ag": ("Ag", 1, "silver", "серебра", "Silver", "Ag"),
}


def _term(symbol, number, monatomic):
    if number == 1:
        return symbol
    return f"{symbol}{number}" if monatomic else f"({symbol}){number}"


def _salts(anion, charge, master, key, ru, en, allowed):
    """Balance formula units for an explicit list of known cation/anion pairs."""
    for token in allowed.split():
        symbol, z, slug, genitive, english, component = _CATIONS[token]
        divisor = gcd(z, charge)
        nc, na = charge // divisor, z // divisor
        formula = _term(symbol, nc, symbol != "NH4") + _term(anion, na, anion in ("Cl", "Br", "I"))
        if (
            key
            in {"phosphate", "hydrogen-phosphate", "citrate", "hydrogen-citrate", "tartrate", "phthalate"}
            and nc > 1
        ):
            english = {2: "Di", 3: "Tri"}[nc] + english.lower()
        _add(f"{slug}-{key}", formula, f"{ru} {genitive}", f"{english} {en}", {component: nc, master: na})


_salts("Cl", 1, "Cl", "chloride", "Хлорид", "chloride", "Li Na K NH4 Mg Ca Sr Ba Al Zn Mn Fe Fe3 Co Ni Cu")
_salts("Br", 1, "Br", "bromide", "Бромид", "bromide", "Li Na K NH4 Mg Ca Sr Zn Mn Fe Co Ni Cu")
_salts("I", 1, "I", "iodide", "Иодид", "iodide", "Li Na K NH4 Mg Ca Sr Zn Mn Fe Co Ni")
_salts("NO3", 1, "N(5)", "nitrate", "Нитрат", "nitrate", "Li Na K Mg Ca Sr Al Zn Mn Fe3 Co Ni Cu Ag")
_salts("SO4", 2, "S(6)", "sulfate", "Сульфат", "sulfate", "Li Na K NH4 Mg Al Zn Mn Fe Fe3 Co Ni Cu")
_salts("HSO4", 1, "S(6)", "hydrogen-sulfate", "Гидросульфат", "hydrogen sulfate", "Na K NH4")
_salts("CO3", 2, "C(4)", "carbonate", "Карбонат", "carbonate", "Na K")
_salts("HCO3", 1, "C(4)", "bicarbonate", "Гидрокарбонат", "bicarbonate", "Na K NH4")
_salts("H2PO4", 1, "P", "dihydrogen-phosphate", "Дигидрофосфат", "dihydrogen phosphate", "Li Na K NH4")
_salts("HPO4", 2, "P", "hydrogen-phosphate", "Гидрофосфат", "hydrogen phosphate", "Na K NH4")
_salts("PO4", 3, "P", "phosphate", "Ортофосфат", "phosphate", "Na K")
_salts("C2H3O2", 1, "Acetate", "acetate", "Ацетат", "acetate", "Li Na K NH4 Mg Ca Sr Zn Mn Fe Co Ni Cu")
_salts("HCOO", 1, "Formate", "formate", "Формиат", "formate", "Li Na K NH4 Mg Ca Sr Zn Mn Co Ni Cu")
_salts("C3H5O2", 1, "Propionate", "propionate", "Пропионат", "propionate", "Na K NH4 Ca Mg")
_salts("C4H7O2", 1, "Butyrate", "butyrate", "Бутират", "butyrate", "Na K Ca")
_salts("C7H5O2", 1, "Benzoate", "benzoate", "Бензоат", "benzoate", "Na K NH4 Ca")
_salts("C7H5O3", 1, "Salicylate", "salicylate", "Салицилат", "salicylate", "Na K")
_salts("C8H5O4", 1, "Phthalate", "hydrogen-phthalate", "Гидрофталат", "hydrogen phthalate", "Na K")
_salts("C8H4O4", 2, "Phthalate", "phthalate", "Фталат", "phthalate", "Na K")
_salts("C4H4O6", 2, "Tartarate", "tartrate", "Тартрат", "tartrate", "Na K NH4")
_salts("C4H5O6", 1, "Tartarate", "hydrogen-tartrate", "Гидротартрат", "hydrogen tartrate", "Na K")
_salts("C6H5O7", 3, "Citrate", "citrate", "Цитрат", "citrate", "Na K NH4")
_salts("C6H6O7", 2, "Citrate", "hydrogen-citrate", "Гидроцитрат", "hydrogen citrate", "Na NH4")
_salts("C6H7O7", 1, "Citrate", "dihydrogen-citrate", "Дигидроцитрат", "dihydrogen citrate", "Na K")

_add(
    "sodium-glutamate",
    "NaC5H8NO4",
    "L-глутамат натрия",
    "Monosodium L-glutamate",
    {"Na": 1, "Glutamate": 1},
)
_add(
    "potassium-glutamate",
    "KC5H8NO4",
    "L-глутамат калия",
    "Monopotassium L-glutamate",
    {"K": 1, "Glutamate": 1},
)
_add("disodium-edta", "Na2C10H14N2O8", "ЭДТА, динатриевая соль", "Disodium EDTA", {"Na": 2, "Edta": 1})
_add(
    "tetrasodium-edta",
    "Na4C10H12N2O8",
    "ЭДТА, тетранатриевая соль",
    "Tetrasodium EDTA",
    {"Na": 4, "Edta": 1},
)
_add("sodium-tetraborate", "Na2B4O7", "Тетраборат натрия", "Sodium tetraborate", {"Na": 2, "B": 4})
_add("potassium-tetraborate", "K2B4O7", "Тетраборат калия", "Potassium tetraborate", {"K": 2, "B": 4})
_add(
    "potassium-alum",
    "KAl(SO4)2·12H2O",
    "Алюмокалиевые квасцы",
    "Potassium aluminum sulfate dodecahydrate",
    {"K": 1, "Al": 1, "S(6)": 2},
)
_add(
    "ammonium-alum",
    "NH4Al(SO4)2·12H2O",
    "Алюмоаммонийные квасцы",
    "Ammonium aluminum sulfate dodecahydrate",
    {"N(-3)": 1, "Al": 1, "S(6)": 2},
)
_add(
    "mohr-salt",
    "(NH4)2Fe(SO4)2·6H2O",
    "Соль Мора",
    "Ammonium iron(II) sulfate hexahydrate",
    {"N(-3)": 2, "Fe(2)": 1, "S(6)": 2},
)
_add(
    "rochelle-salt",
    "KNaC4H4O6·4H2O",
    "Сегнетова соль",
    "Potassium sodium tartrate tetrahydrate",
    {"Na": 1, "K": 1, "Tartarate": 1},
)

_HYDRATES = {
    1: ("моногидрат", "monohydrate"),
    2: ("дигидрат", "dihydrate"),
    3: ("тригидрат", "trihydrate"),
    4: ("тетрагидрат", "tetrahydrate"),
    5: ("пентагидрат", "pentahydrate"),
    6: ("гексагидрат", "hexahydrate"),
    7: ("гептагидрат", "heptahydrate"),
    10: ("декагидрат", "decahydrate"),
    12: ("додекагидрат", "dodecahydrate"),
}


def _hydrates(number, keys):
    ru, en = _HYDRATES[number]
    for key in keys.split():
        original = STOCK_MAP[key]
        formula = original.formula + "·" + (str(number) if number > 1 else "") + "H2O"
        title = {
            "copper-sulfate-pentahydrate": "Медный купорос",
            "iron-sulfate-heptahydrate": "Железный купорос",
        }.get(f"{key}-{en}")
        name = f"{original.ru}, {ru}"
        if title:
            name = f"{title} — {name[0].lower()}{name[1:]}"
        _add(f"{key}-{en}", formula, name, f"{original.en} {en}", original.components, original.kind)


_hydrates(1, "citric lithium-hydroxide manganese-sulfate sodium-carbonate sodium-glutamate")
_hydrates(
    2, "barium-chloride calcium-chloride copper-chloride sodium-citrate disodium-edta sodium-tartrate"
)
_hydrates(3, "sodium-acetate")
_hydrates(4, "iron-chloride manganese-chloride magnesium-acetate cobalt-acetate nickel-acetate")
_hydrates(5, "copper-sulfate")
_hydrates(
    6,
    "magnesium-chloride strontium-chloride iron-iii-chloride cobalt-chloride nickel-chloride nickel-sulfate",
)
_hydrates(7, "iron-sulfate magnesium-sulfate zinc-sulfate cobalt-sulfate sodium-hydrogen-phosphate")
_hydrates(10, "sodium-tetraborate sodium-carbonate sodium-sulfate")
_hydrates(12, "sodium-phosphate sodium-hydrogen-phosphate")
