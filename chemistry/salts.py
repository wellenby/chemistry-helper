"""Qualitative observations in water at 20–25 °C. See docs/salts.md."""

from dataclasses import dataclass
from typing import Final, Literal


@dataclass(frozen=True, slots=True)
class Salt:
    key: str
    name: str
    formula: str
    solid: str
    solution: str | None  # No useful solution colour for practically insoluble salts.
    solubility: Literal["soluble", "slight", "insoluble"]
    note: str
    heated: str | None  # None means unlisted, not unchanged.
    heat_note: str | None
    source: str


_ICSC = "https://chemicalsafety.ilo.org/dyn/icsc/showcard.display?p_card_id="
_JECFA = "https://www.fao.org/fileadmin/user_upload/jecfa_additives/docs/Monograph1/"
_KSP = (
    "https://chem.libretexts.org/Courses/University_of_Missouri/"
    "MU%3A__1330H_%28Keller%29/17%3A_Additional_Aspects_of_Aqueous_Equilibria/"
    "17.4%3A_Solubility_Equilibria"
)
_HALIDES = (
    "https://chem.libretexts.org/Courses/Iowa_State_University/CHEM-3010%253A_Spring__2026/"
    "07%253A_Chemistry_of_the_Main_Group_Elements/7.10%253A_The_Halogens/"
    "7.10.02%253A_Chemical_Properties_of_the_Halogens/7.10.2.06%253A_Testing_for_Halide_Ions"
)
_COBALT = "https://www.ncbi.nlm.nih.gov/books/NBK598325/table/T001.002/"

SALTS: Final[tuple[Salt, ...]] = (
    Salt(
        "copper-sulfate-pentahydrate",
        "Медный купорос",
        "CuSO4·5H2O",
        "синий",
        "голубой",
        "soluble",
        "В кристалле сульфата меди(II) на каждую единицу CuSO₄ приходится пять молекул воды.",
        "белый",
        "После полной потери кристаллизационной воды остаётся белый безводный CuSO₄.",
        _ICSC + "1416&p_version=1",
    ),
    Salt(
        "iron-sulfate-heptahydrate",
        "Железный купорос",
        "FeSO4·7H2O",
        "светло-зелёный",
        "светло-зелёный",
        "soluble",
        "На воздухе ионы железа(II) окисляются, и цвет раствора может измениться.",
        "бурый",
        "Сначала уходит вода. При разложении соли образуется бурый оксид железа(III).",
        _JECFA + "Additive-194.pdf#page=1",
    ),
    Salt(
        "cobalt-chloride-hexahydrate",
        "Хлорид кобальта(II), гексагидрат",
        "CoCl2·6H2O",
        "розовый",
        "розовый",
        "soluble",
        "Кристаллы бывают от розовых до красных. Разбавленный раствор розовый.",
        "синий",
        "Вода уходит в несколько стадий. Полностью обезвоженный хлорид кобальта(II) синий.",
        _COBALT,
    ),
    Salt(
        "malachite",
        "Малахит",
        "Cu2CO3(OH)2",
        "зелёный",
        None,
        "insoluble",
        "Малахит — основной карбонат меди(II). В природе встречаются разные оттенки зелёного.",
        "чёрный",
        "Малахит разлагается на чёрный оксид меди(II), воду и углекислый газ.",
        "https://www.handbookofmineralogy.org/pdfs/malachite.pdf#page=1",
    ),
    Salt(
        "potassium-permanganate",
        "Перманганат калия",
        "KMnO4",
        "тёмно-фиолетовый",
        "фиолетовый",
        "soluble",
        "Бытовое название — марганцовка. При 20 °C в 100 мл воды растворяется около 6,4 г соли.",
        None,
        None,
        _ICSC + "0672&p_lang=en&p_version=2",
    ),
    Salt(
        "copper-sulfate",
        "Сульфат меди(II), безводный",
        "CuSO4",
        "белый",
        "голубой",
        "soluble",
        "Раствор становится голубым, когда ионы меди(II) связываются с молекулами воды.",
        None,
        None,
        _ICSC + "0751&p_version=2",
    ),
    Salt(
        "cobalt-chloride",
        "Хлорид кобальта(II), безводный",
        "CoCl2",
        "синий",
        "розовый",
        "soluble",
        "Сухая соль бледно-синяя. При поглощении влаги её цвет меняется на розовый.",
        None,
        None,
        "https://www.inchem.org/documents/icsc/icsc/eics0783.htm",
    ),
    Salt(
        "sodium-chloride",
        "Хлорид натрия",
        "NaCl",
        "белый",
        "бесцветный",
        "soluble",
        "Поваренная соль. Отдельные кристаллы бесцветны, а россыпь выглядит белой.",
        None,
        None,
        "https://chem.libretexts.org/Bookshelves/Inorganic_Chemistry/"
        "Map%3A_Inorganic_Chemistry_%28Housecroft%29/"
        "06%3A_Structures_and_Energetics_of_Metallic_and_Ionic_solids/"
        "6.11%3A_Ionic_Lattices/6.11A%3A_Structure_-_Rock_Salt_%28NaCl%29",
    ),
    Salt(
        "potassium-chloride",
        "Хлорид калия",
        "KCl",
        "белый",
        "бесцветный",
        "soluble",
        "Чистый хлорид калия образует бесцветные кристаллы. В виде порошка он выглядит белым.",
        None,
        None,
        _JECFA + "Additive-334.pdf#page=1",
    ),
    Salt(
        "sodium-bicarbonate",
        "Гидрокарбонат натрия",
        "NaHCO3",
        "белый",
        "бесцветный",
        "soluble",
        "Пищевая сода. Водный раствор имеет слабощелочную реакцию.",
        "белый",
        "Пищевая сода разлагается на белый карбонат натрия, воду и углекислый газ.",
        _ICSC + "1044",
    ),
    Salt(
        "sodium-carbonate",
        "Карбонат натрия",
        "Na2CO3",
        "белый",
        "бесцветный",
        "soluble",
        "Кальцинированная сода. Её водный раствор имеет щелочную реакцию.",
        None,
        None,
        _ICSC + "1135&p_version=1",
    ),
    Salt(
        "potassium-nitrate",
        "Нитрат калия",
        "KNO3",
        "белый",
        "бесцветный",
        "soluble",
        "Калийная селитра. Растворимость этой соли в воде заметно растёт с температурой.",
        None,
        None,
        "https://inchem.org/documents/icsc/icsc/eics0184.htm",
    ),
    Salt(
        "sodium-sulfate",
        "Сульфат натрия",
        "Na2SO4",
        "белый",
        "бесцветный",
        "soluble",
        "Безводный сульфат натрия поглощает влагу из воздуха.",
        None,
        None,
        "https://inchem.org/documents/icsc/icsc/eics0952.htm",
    ),
    Salt(
        "magnesium-sulfate-heptahydrate",
        "Сульфат магния, гептагидрат",
        "MgSO4·7H2O",
        "белый",
        "бесцветный",
        "soluble",
        "Английская соль. Отдельные кристаллы бесцветны, порошок белый.",
        None,
        None,
        _JECFA + "Additive-268.pdf#page=1",
    ),
    Salt(
        "calcium-sulfate-dihydrate",
        "Гипс",
        "CaSO4·2H2O",
        "белый",
        "бесцветный",
        "slight",
        "Гипс — дигидрат сульфата кальция. В 100 мл воды при 20 °C растворяется около 0,2 г.",
        "белый",
        "При частичной потере воды образуется белый полугидрат сульфата кальция.",
        _ICSC + "1734&p_lang=en&p_version=2",
    ),
    Salt(
        "silver-sulfate",
        "Сульфат серебра",
        "Ag2SO4",
        "белый",
        "бесцветный",
        "slight",
        "В воде сульфат серебра растворяется заметно лучше хлорида серебра.",
        None,
        None,
        _KSP,
    ),
    Salt(
        "calcium-carbonate",
        "Карбонат кальция",
        "CaCO3",
        "белый",
        None,
        "insoluble",
        "Карбонат кальция входит в состав мела, известняка и мрамора.",
        "белый",
        "При разложении остаётся белый оксид кальция и выделяется углекислый газ.",
        _ICSC + "1193&p_lang=en&p_version=2",
    ),
    Salt(
        "barium-sulfate",
        "Сульфат бария",
        "BaSO4",
        "белый",
        None,
        "insoluble",
        "По белому осадку сульфата бария в качественном анализе распознают сульфат-ионы.",
        None,
        None,
        _KSP,
    ),
    Salt(
        "silver-chloride",
        "Хлорид серебра",
        "AgCl",
        "белый",
        None,
        "insoluble",
        "Свежий осадок белый. Под действием света он темнеет.",
        None,
        None,
        _HALIDES,
    ),
    Salt(
        "silver-bromide",
        "Бромид серебра",
        "AgBr",
        "кремовый",
        None,
        "insoluble",
        "У свежего осадка слабый кремовый оттенок. На свету цвет со временем меняется.",
        None,
        None,
        _HALIDES,
    ),
    Salt(
        "silver-iodide",
        "Иодид серебра",
        "AgI",
        "жёлтый",
        None,
        "insoluble",
        "Осадок бледно-жёлтый. В воде эта соль растворяется хуже бромида серебра.",
        None,
        None,
        _HALIDES,
    ),
    Salt(
        "silver-sulfide",
        "Сульфид серебра",
        "Ag2S",
        "чёрный",
        None,
        "insoluble",
        "Тёмный налёт на серебряных изделиях состоит в основном из сульфида серебра.",
        None,
        None,
        _KSP,
    ),
)
