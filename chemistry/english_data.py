"""US English labels and notes for the original reference catalog."""

# Stable identifiers allow English searches regardless of the interface language.
EN_NAMES: dict[str, str] = {
    "phosphoric": "Phosphoric acid",
    "citric": "Citric acid",
    "sulfuric": "Sulfuric acid",
    "carbonic": "Carbonic acid",
    "oxalic": "Oxalic acid",
    "succinic": "Succinic acid",
    "malic": "Malic acid",
    "malonic": "Malonic acid",
    "tartaric": "D-Tartaric acid",
    "hydrochloric": "Hydrochloric acid",
    "nitric": "Nitric acid",
    "hydrobromic": "Hydrobromic acid",
    "hydroiodic": "Hydroiodic acid",
    "perchloric": "Perchloric acid",
    "acetic": "Acetic acid",
    "formic": "Formic acid",
    "propionic": "Propionic acid",
    "benzoic": "Benzoic acid",
    "ammonia": "Ammonia",
    "sodium-hydroxide": "Sodium hydroxide",
    "potassium-hydroxide": "Potassium hydroxide",
    "lithium-hydroxide": "Lithium hydroxide",
    "calcium-hydroxide": "Calcium hydroxide",
    "strontium-hydroxide": "Strontium hydroxide",
    "barium-hydroxide": "Barium hydroxide",
    "methylamine": "Methylamine",
    "ethylamine": "Ethylamine",
    "dimethylamine": "Dimethylamine",
    "trimethylamine": "Trimethylamine",
    "pyridine": "Pyridine",
    "copper-sulfate-pentahydrate": "Copper(II) sulfate pentahydrate",
    "iron-sulfate-heptahydrate": "Iron(II) sulfate heptahydrate",
    "cobalt-chloride-hexahydrate": "Cobalt(II) chloride hexahydrate",
    "malachite": "Malachite",
    "potassium-permanganate": "Potassium permanganate",
    "copper-sulfate": "Anhydrous copper(II) sulfate",
    "cobalt-chloride": "Anhydrous cobalt(II) chloride",
    "sodium-chloride": "Sodium chloride",
    "potassium-chloride": "Potassium chloride",
    "sodium-bicarbonate": "Sodium bicarbonate",
    "sodium-carbonate": "Sodium carbonate",
    "potassium-nitrate": "Potassium nitrate",
    "sodium-sulfate": "Sodium sulfate",
    "magnesium-sulfate-heptahydrate": "Magnesium sulfate heptahydrate",
    "calcium-sulfate-dihydrate": "Gypsum",
    "silver-sulfate": "Silver sulfate",
    "calcium-carbonate": "Calcium carbonate",
    "barium-sulfate": "Barium sulfate",
    "silver-chloride": "Silver chloride",
    "silver-bromide": "Silver bromide",
    "silver-iodide": "Silver iodide",
    "silver-sulfide": "Silver sulfide",
}

# Russian source strings match the data modules exactly, including Unicode subscripts.
EN_DATA: dict[str, str] = {
    # Acids
    "Ортофосфорная кислота": EN_NAMES["phosphoric"],
    "Отдаёт три протона поочерёдно. На первой ступени образуется ион H₂PO₄⁻.": (
        "It donates three protons in sequence. The first step produces the H₂PO₄⁻ ion."
    ),
    "Лимонная кислота": EN_NAMES["citric"],
    "Каждая из трёх карбоксильных групп может отдать один протон.": (
        "Each of its three carboxyl groups can donate one proton."
    ),
    "Серная кислота": EN_NAMES["sulfuric"],
    "Первая ступень диссоциации практически полная. Ион HSO₄⁻ отдаёт второй протон частично.": (
        "The first dissociation is nearly complete. Only some HSO₄⁻ ions donate a second proton."
    ),
    "Угольная кислота": EN_NAMES["carbonic"],
    "Константа первой ступени учитывает и растворённый CO₂, и молекулы H₂CO₃.": (
        "The first dissociation constant accounts for both dissolved CO₂ and H₂CO₃ molecules."
    ),
    "Щавелевая кислота": EN_NAMES["oxalic"],
    "При потере первого протона образуется гидрооксалат, второго — оксалат.": (
        "Losing the first proton forms hydrogen oxalate. Losing the second forms oxalate."
    ),
    "Янтарная кислота": EN_NAMES["succinic"],
    "Содержит две карбоксильные группы. При потере двух протонов образуется сукцинат.": (
        "It has two carboxyl groups. Losing both acidic protons forms the succinate ion."
    ),
    "Яблочная кислота": EN_NAMES["malic"],
    "Обе ступени диссоциации связаны с карбоксильными группами.": (
        "Each dissociation step releases a proton from a carboxyl group."
    ),
    "Малоновая кислота": EN_NAMES["malonic"],
    "Две группы –COOH разделены одной группой –CH₂–.": (
        "A single –CH₂– group separates the two –COOH groups."
    ),
    "D-винная кислота": EN_NAMES["tartaric"],
    "Две карбоксильные группы отдают протоны поочерёдно. Константы указаны для D-изомера.": (
        "The two carboxyl groups donate protons in sequence. The constants are for the D isomer."
    ),
    "Соляная кислота": EN_NAMES["hydrochloric"],
    "Водный раствор хлороводорода. В разбавленном растворе преобладают ионы H₃O⁺ и Cl⁻.": (
        "Hydrogen chloride dissolved in water. H₃O⁺ and Cl⁻ are the main ions in dilute solutions."
    ),
    "Азотная кислота": EN_NAMES["nitric"],
    "При передаче протона воде образуется нитрат-ион NO₃⁻.": (
        "Transferring a proton to water leaves a nitrate ion, NO₃⁻."
    ),
    "Бромоводородная кислота": EN_NAMES["hydrobromic"],
    "Молекула HBr отдаёт протон воде. Образуются ионы H₃O⁺ и Br⁻.": (
        "HBr donates a proton to water, forming H₃O⁺ and Br⁻ ions."
    ),
    "Иодоводородная кислота": EN_NAMES["hydroiodic"],
    "При передаче протона воде образуется иодид-ион I⁻.": (
        "Transferring a proton to water leaves an iodide ion, I⁻."
    ),
    "Хлорная кислота": EN_NAMES["perchloric"],
    "При передаче протона воде образуется перхлорат-ион ClO₄⁻.": (
        "Transferring a proton to water leaves a perchlorate ion, ClO₄⁻."
    ),
    "Уксусная кислота": EN_NAMES["acetic"],
    "Протон отдаёт группа –COOH. Сопряжённое основание этой кислоты — ацетат-ион.": (
        "The –COOH group donates a proton. The acetate ion is the conjugate base."
    ),
    "Муравьиная кислота": EN_NAMES["formic"],
    "Сильнее уксусной кислоты. После отдачи протона остаётся формиат-ион.": (
        "It is stronger than acetic acid. Donating a proton leaves a formate ion."
    ),
    "Пропионовая кислота": EN_NAMES["propionic"],
    "Содержит одну группу –COOH. Немного слабее уксусной кислоты.": (
        "It has one –COOH group and is slightly weaker than acetic acid."
    ),
    "Бензойная кислота": EN_NAMES["benzoic"],
    "Карбоксильная группа связана с бензольным кольцом. Растворимость в воде ограничена.": (
        "The carboxyl group is attached to a benzene ring. Its solubility in water is limited."
    ),
    # Bases
    "Аммиак": EN_NAMES["ammonia"],
    "Принимает протон от воды. Образуются ионы аммония NH₄⁺ и гидроксид-ионы OH⁻.": (
        "It accepts a proton from water, forming ammonium (NH₄⁺) and hydroxide (OH⁻) ions."
    ),
    "Гидроксид натрия": EN_NAMES["sodium-hydroxide"],
    "В воде диссоциирует на ионы Na⁺ и OH⁻ в отношении 1 к 1.": (
        "In water, it dissociates into equal numbers of Na⁺ and OH⁻ ions."
    ),
    "Гидроксид калия": EN_NAMES["potassium-hydroxide"],
    "Один моль растворённого KOH даёт один моль гидроксид-ионов.": (
        "One mole of dissolved KOH yields one mole of hydroxide ions."
    ),
    "Гидроксид лития": EN_NAMES["lithium-hydroxide"],
    "В разбавленном растворе практически полностью диссоциирует на Li⁺ и OH⁻.": (
        "In dilute solutions, it dissociates almost completely into Li⁺ and OH⁻ ions."
    ),
    "Гидроксид кальция": EN_NAMES["calcium-hydroxide"],
    "Растворимость ограничена. На каждый ион Ca²⁺ приходится два иона OH⁻.": (
        "Its solubility is limited. Each Ca²⁺ ion is accompanied by two OH⁻ ions."
    ),
    "Гидроксид стронция": EN_NAMES["strontium-hydroxide"],
    "На один моль растворённого основания приходится два моля гидроксид-ионов.": (
        "Each mole of dissolved base yields two moles of hydroxide ions."
    ),
    "Гидроксид бария": EN_NAMES["barium-hydroxide"],
    "В разбавленном растворе на каждый ион Ba²⁺ приходится два иона OH⁻.": (
        "In dilute solutions, there are two OH⁻ ions for every Ba²⁺ ion."
    ),
    "Метиламин": EN_NAMES["methylamine"],
    "Протон присоединяется к атому азота. В воде метиламин сильнее аммиака.": (
        "The nitrogen atom accepts a proton. In water, methylamine is a stronger base than ammonia."
    ),
    "Этиламин": EN_NAMES["ethylamine"],
    "В воде часть молекул принимает протон и превращается в ионы C₂H₅NH₃⁺.": (
        "In water, some molecules accept a proton and become C₂H₅NH₃⁺ ions."
    ),
    "Диметиламин": EN_NAMES["dimethylamine"],
    "С атомом азота связаны две метильные группы. Молекула принимает один протон.": (
        "Two methyl groups are bonded to the nitrogen atom. The molecule accepts one proton."
    ),
    "Триметиламин": EN_NAMES["trimethylamine"],
    "У атома азота есть свободная электронная пара, поэтому он может принять протон.": (
        "The nitrogen atom can accept a proton because it has a lone pair of electrons."
    ),
    "Пиридин": EN_NAMES["pyridine"],
    "Протон присоединяется к атому азота в кольце. В воде пиридин слабее аммиака.": (
        "The nitrogen atom in the ring accepts a proton. In water, pyridine is a weaker base than ammonia."
    ),
    # Salts and thermal changes
    "Медный купорос": EN_NAMES["copper-sulfate-pentahydrate"],
    "В кристалле сульфата меди(II) на каждую единицу CuSO₄ приходится пять молекул воды.": (
        "The crystal contains five water molecules per formula unit of CuSO₄."
    ),
    "После полной потери кристаллизационной воды остаётся белый безводный CuSO₄.": (
        "Once all the water of crystallization is gone, white anhydrous CuSO₄ remains."
    ),
    "Железный купорос": EN_NAMES["iron-sulfate-heptahydrate"],
    "На воздухе ионы железа(II) окисляются, и цвет раствора может измениться.": (
        "Exposure to air oxidizes iron(II) ions and can change the color of the solution."
    ),
    "Сначала уходит вода. При разложении соли образуется бурый оксид железа(III).": (
        "The crystals first lose water. The salt then decomposes to form brown iron(III) oxide."
    ),
    "Хлорид кобальта(II), гексагидрат": EN_NAMES["cobalt-chloride-hexahydrate"],
    "Кристаллы бывают от розовых до красных. Разбавленный раствор розовый.": (
        "The crystals range from pink to red. Dilute solutions are pink."
    ),
    "Вода уходит в несколько стадий. Полностью обезвоженный хлорид кобальта(II) синий.": (
        "The crystals lose water in stages. Fully dehydrated cobalt(II) chloride is blue."
    ),
    "Малахит": EN_NAMES["malachite"],
    "Малахит — основной карбонат меди(II). В природе встречаются разные оттенки зелёного.": (
        "Malachite is a basic copper(II) carbonate that occurs naturally in shades of green."
    ),
    "Малахит разлагается на чёрный оксид меди(II), воду и углекислый газ.": (
        "Malachite decomposes into black copper(II) oxide, water, and carbon dioxide."
    ),
    "Перманганат калия": EN_NAMES["potassium-permanganate"],
    "Бытовое название — марганцовка. При 20 °C в 100 мл воды растворяется около 6,4 г соли.": (
        "Also called permanganate of potash. At 20 °C, about 6.4 g dissolves in 100 mL of water."
    ),
    "Сульфат меди(II), безводный": EN_NAMES["copper-sulfate"],
    "Раствор становится голубым, когда ионы меди(II) связываются с молекулами воды.": (
        "The solution turns light blue as water molecules bind to copper(II) ions."
    ),
    "Хлорид кобальта(II), безводный": EN_NAMES["cobalt-chloride"],
    "Сухая соль бледно-синяя. При поглощении влаги её цвет меняется на розовый.": (
        "The dry salt is pale blue. It turns pink as it absorbs moisture."
    ),
    "Хлорид натрия": EN_NAMES["sodium-chloride"],
    "Поваренная соль. Отдельные кристаллы бесцветны, а россыпь выглядит белой.": (
        "Table salt. Individual crystals are colorless, but a pile of crystals looks white."
    ),
    "Хлорид калия": EN_NAMES["potassium-chloride"],
    "Чистый хлорид калия образует бесцветные кристаллы. В виде порошка он выглядит белым.": (
        "Pure potassium chloride forms colorless crystals. The powder looks white."
    ),
    "Гидрокарбонат натрия": EN_NAMES["sodium-bicarbonate"],
    "Пищевая сода. Водный раствор имеет слабощелочную реакцию.": (
        "Baking soda forms a mildly alkaline solution in water."
    ),
    "Пищевая сода разлагается на белый карбонат натрия, воду и углекислый газ.": (
        "Baking soda decomposes into white sodium carbonate, water, and carbon dioxide."
    ),
    "Карбонат натрия": EN_NAMES["sodium-carbonate"],
    "Кальцинированная сода. Её водный раствор имеет щелочную реакцию.": (
        "Also known as soda ash. It forms an alkaline solution in water."
    ),
    "Нитрат калия": EN_NAMES["potassium-nitrate"],
    "Калийная селитра. Растворимость этой соли в воде заметно растёт с температурой.": (
        "Also called saltpeter. Its solubility in water increases sharply with temperature."
    ),
    "Сульфат натрия": EN_NAMES["sodium-sulfate"],
    "Безводный сульфат натрия поглощает влагу из воздуха.": (
        "Anhydrous sodium sulfate absorbs moisture from the air."
    ),
    "Сульфат магния, гептагидрат": EN_NAMES["magnesium-sulfate-heptahydrate"],
    "Английская соль. Отдельные кристаллы бесцветны, порошок белый.": (
        "Also known as Epsom salt. Individual crystals are colorless, but the powder is white."
    ),
    "Гипс": EN_NAMES["calcium-sulfate-dihydrate"],
    "Гипс — дигидрат сульфата кальция. В 100 мл воды при 20 °C растворяется около 0,2 г.": (
        "Gypsum is calcium sulfate dihydrate. At 20 °C, about 0.2 g dissolves in 100 mL of water."
    ),
    "При частичной потере воды образуется белый полугидрат сульфата кальция.": (
        "Partial dehydration produces white calcium sulfate hemihydrate."
    ),
    "Сульфат серебра": EN_NAMES["silver-sulfate"],
    "В воде сульфат серебра растворяется заметно лучше хлорида серебра.": (
        "Silver sulfate is much more soluble in water than silver chloride."
    ),
    "Карбонат кальция": EN_NAMES["calcium-carbonate"],
    "Карбонат кальция входит в состав мела, известняка и мрамора.": (
        "Chalk, limestone, and marble all contain calcium carbonate."
    ),
    "При разложении остаётся белый оксид кальция и выделяется углекислый газ.": (
        "Decomposition releases carbon dioxide and leaves white calcium oxide."
    ),
    "Сульфат бария": EN_NAMES["barium-sulfate"],
    "По белому осадку сульфата бария в качественном анализе распознают сульфат-ионы.": (
        "In qualitative analysis, a white precipitate of barium sulfate indicates sulfate ions."
    ),
    "Хлорид серебра": EN_NAMES["silver-chloride"],
    "Свежий осадок белый. Под действием света он темнеет.": (
        "The fresh precipitate is white. It darkens when exposed to light."
    ),
    "Бромид серебра": EN_NAMES["silver-bromide"],
    "У свежего осадка слабый кремовый оттенок. На свету цвет со временем меняется.": (
        "The fresh precipitate is pale cream. Its color changes over time in the light."
    ),
    "Иодид серебра": EN_NAMES["silver-iodide"],
    "Осадок бледно-жёлтый. В воде эта соль растворяется хуже бромида серебра.": (
        "The precipitate is pale yellow. Silver iodide is less soluble in water than silver bromide."
    ),
    "Сульфид серебра": EN_NAMES["silver-sulfide"],
    "Тёмный налёт на серебряных изделиях состоит в основном из сульфида серебра.": (
        "The dark tarnish on silver objects consists mainly of silver sulfide."
    ),
    # Search terms and common names
    "хлороводородная": "hydrogen chloride",
    "фосфорная": "orthophosphoric acid",
    "этановая": "ethanoic acid",
    "метановая": "methanoic acid",
    "пропановая": "propanoic acid",
    "нашатырный спирт": "aqueous ammonia",
    "едкий натр каустическая сода": "caustic soda, lye",
    "едкое кали": "caustic potash",
    "гашёная известь": "slaked lime",
    "сульфат меди II пентагидрат": "copper sulfate pentahydrate, blue vitriol",
    "сульфат железа II гептагидрат": "ferrous sulfate heptahydrate, green vitriol",
    "основной карбонат меди": "basic copper carbonate",
    "пищевая сода": "baking soda, sodium hydrogen carbonate",
    "поваренная соль": "table salt",
    "марганцовка": "permanganate of potash",
    "сульфат кальция дигидрат": "calcium sulfate dihydrate",
    "английская соль": "Epsom salt",
    "калийная селитра": "saltpeter",
    "кальцинированная сода": "soda ash",
    "мел": "chalk",
    # Color and solubility filters
    "бесцветный": "colorless",
    "белый": "white",
    "синий": "blue",
    "голубой": "light blue",
    "светло-зелёный": "pale green",
    "зелёный": "green",
    "розовый": "pink",
    "жёлтый": "yellow",
    "кремовый": "cream",
    "фиолетовый": "purple",
    "тёмно-фиолетовый": "dark purple",
    "бурый": "brown",
    "чёрный": "black",
    "Растворимая": "Soluble",
    "Малорастворимая": "Slightly soluble",
    "Практически нерастворимая": "Practically insoluble",
}
