"""American English interface text. Numbered placeholders take preformatted values."""

EN_UI: dict[str, str] = {
    # Window, reference guide and dialogs
    (
        "В модели одно вещество растворено в чистой воде при 25 °C. Для каждой концентрации "
        "программа рассчитывает равновесие с учётом всех указанных ступеней диссоциации и ионизации "
        "воды.\n\n"
        "Активности ионов приближённо заменены концентрациями. Примеси, буферы и поглощение CO₂ из "
        "воздуха в расчёт не входят. Интервалы включают обе границы после округления pH до сотых.\n\n"
        "Разные вещества могут давать одинаковый pH. Результаты помогают сравнивать вещества из "
        "справочника и не устанавливают состав реального образца."
    ): (
        "The model assumes a single solute in pure water at 25 °C. For each concentration, it "
        "calculates equilibrium using all listed dissociation steps and the self-ionization of "
        "water.\n\n"
        "The model approximates ion activities with concentrations. It excludes impurities, buffers "
        "and uptake of CO₂ from the air. Both ends of the pH range are included after rounding to "
        "two decimal places.\n\n"
        "Different substances can give the same pH. Use the results to compare substances in the "
        "reference guide. They cannot establish the composition of a real sample."
    ),
    (
        "Для воды при 20–25 °C принята учебная шкала растворимости.\n\n"
        "Растворимые — более 0,1 моль/л.\n"
        "Малорастворимые — от 0,01 до 0,1 моль/л.\n"
        "Практически нерастворимые — менее 0,01 моль/л. Для них цвет раствора не указан.\n\n"
        "Оттенки условны и зависят от концентрации, освещения и формы кристаллов. При нагревании "
        "показан цвет твёрдого остатка на указанной стадии превращения. Раздел предназначен для "
        "изучения свойств по справочным данным."
    ): (
        "This guide uses a simplified solubility scale for water at 20–25 °C.\n\n"
        "Soluble — above 0.1 mol/L.\n"
        "Slightly soluble — 0.01 to 0.1 mol/L.\n"
        "Practically insoluble — below 0.01 mol/L. Solution colors are omitted for these salts.\n\n"
        "The colors shown are approximate. Actual shades depend on concentration, lighting and "
        "crystal shape. The heating view shows the color of the solid residue at the specified "
        "stage. These descriptions are for reference."
    ),
    "Убрать из избранного": "Remove from Favorites",
    "В избранное": "Add to Favorites",
    "Параметры": "Filters",
    "Сбросить": "Reset",
    "Снять ограничения подбора": "Clear all filters",
    "Результат": "Result",
    "Показать все совпадения": "Show all matches",
    "Предыдущее вещество": "Previous substance",
    "Следующее вещество": "Next substance",
    "Копировать формулу": "Copy formula",
    "Молярная масса": "Molar mass",
    "Подробнее": "View details",
    "Нет совпадений": "No matches",
    "Измените параметры или сбросьте фильтры.": "Try changing or resetting the filters.",
    "Расчёт pH": "How pH is calculated",
    "{0} из {1}": "{0} of {1}",
    " г/моль": " g/mol",
    " соль. ": " salt. ",
    "Не удалось прочитать избранное. Файл сохранён без изменений.": (
        "Could not load favorites. The original file is unchanged."
    ),
    "Лаборатория": "Lab",
    "Растворы": "Solutions",
    "Соли": "Salts",
    "Подбор вещества": "Substance finder",
    "Боковая панель (F9)": "Toggle sidebar (F9)",
    "Поиск по справочнику": "Search reference guide",
    "Справка по разделу": "Help for this section",
    "О приложении": "About Chemistry Helper",
    "Главное меню": "Main menu",
    "Найти вещество (Ctrl+F)": "Find a substance (Ctrl+F)",
    "Свойства солей": "Salt properties",
    "Избранное": "Favorites",
    "Формула скопирована": "Formula copied",
    "Не удалось сохранить избранное": "Could not save favorites",
    "Добавлено в избранное": "Added to Favorites",
    "Удалено из избранного": "Removed from Favorites",
    "Здесь появятся избранные вещества": "Your favorite substances will appear here",
    "Нажмите звезду рядом с формулой, чтобы сохранить вещество.": (
        "Click the star next to a formula to save the substance."
    ),
    "Открыть справочник": "Browse reference guide",
    "Подходящие вещества": "Matching substances",
    "Название или формула": "Name or formula",
    "Ничего не найдено": "No results",
    "Попробуйте другое название или формулу.": "Try a different name or formula.",
    "Карточка вещества": "Substance details",
    "Навеска": "Sample mass",
    "В раствор A": "Use as A",
    "В раствор B": "Use as B",
    "Основность": "Proticity",
    "Эквиваленты": "Equivalents",
    "Сильная": "Strong",
    "Слабая": "Weak",
    "Сильное": "Strong",
    "Слабое": "Weak",
    "Сила": "Strength",
    "pH при ": "pH at ",
    "Твёрдая соль": "Solid salt",
    "Раствор": "Solution",
    "Нет данных": "No data",
    "Растворимость": "Solubility",
    "После нагревания": "After heating",
    "Открыть источник данных": "View data source",
    "Понятно": "Got it",
    "Модель смешивания": "Mixing model",
    "Расчёты": "Calculations",
    "Моделирование водных растворов и химический справочник.": (
        "Model aqueous solutions and explore a chemistry reference guide."
    ),
    # Filters, labels and tooltips
    "Водные растворы  ·  25 °C": "Aqueous solutions  ·  25 °C",
    "Навеска, разбавление и титрование": "Sample mass, dilution and titration",
    "Подбор по основности, силе и pH раствора": "Filter by proticity, strength and pH",
    "Подбор по числу эквивалентов, силе и pH": "Filter by equivalents, strength and pH",
    "Цвет кристаллов и водного раствора": "Colors of crystals and aqueous solutions",
    "Цвет соли до и после нагревания": "Salt color before and after heating",
    "Растворимость солей в воде при 20–25 °C": "Solubility of salts in water at 20–25 °C",
    "Любая": "Any",
    "Одноосновная": "Monoprotic",
    "Двухосновная": "Diprotic",
    "Трёхосновная": "Triprotic",
    "Любое": "Any",
    "Один": "One",
    "Два": "Two",
    "Диапазон pH": "pH range",
    "Любой": "Any",
    "Концентрация": "Concentration",
    "Без данных": "No data",
    "Растворимая": "Soluble",
    "Малорастворимая": "Slightly soluble",
    "Практ. нерастворимая": "Practically insoluble",
    "В воде": "In water",
    "До нагревания": "Before heating",
    "Цвет соли": "Salt color",
    "После нагрева": "After heating",
    "Смена цвета": "Color change",
    "Неважно": "Either",
    "Да": "Yes",
    "Нет": "No",
    "Цвет раствора": "Solution color",
    "Число протонов, которые может отдать одна молекула кислоты": (
        "Number of protons one acid molecule can donate"
    ),
    "Сила электролита по первой ступени диссоциации": "Strength based on the first dissociation step",
    "Обе границы включены. Учитывается pH, округлённый до сотых": (
        "Includes both limits after rounding pH to two decimal places"
    ),
    "Количество вещества в одном литре раствора": "Amount of solute in one liter of solution",
    "Обычный цвет кристаллов, порошка или свежего осадка": (
        "Typical color of the crystals, powder or fresh precipitate"
    ),
    "Для практически нерастворимых солей цвет раствора не указан": (
        "Solution colors are omitted for practically insoluble salts"
    ),
    "Растворимость в воде при 20–25 °C": "Solubility in water at 20–25 °C",
    "Цвет твёрдого остатка на указанной стадии превращения": (
        "Color of the solid residue at the specified stage"
    ),
    "Отличается ли цвет остатка от исходной соли": (
        "Whether the residue differs in color from the original salt"
    ),
    "Число ионов OH⁻ на формульную единицу или протонов, принимаемых молекулой": (
        "Number of OH⁻ ions per formula unit or protons a molecule can accept"
    ),
    "pH раствора": "Solution pH",
    "Как рассчитан pH": "How pH is calculated",
    "Кислая": "Acidic",
    "Щелочная": "Alkaline",
    "Нейтральная": "Neutral",
    "{0} среда  ·  25 °C": "{0}  ·  25 °C",
    "Цвет твёрдого вещества": "Solid color",
    "Водный раствор": "Aqueous solution",
    "Сравнение цветов": "Color comparison",
    # Solution mixing, concentration calculations and CSV export
    (
        "Модель рассчитывает равновесие двух водных растворов при 25 °C. Учитываются ионизация "
        "воды, все ступени кислот и баланс зарядов. Концентрации от 10⁻⁷ до 0,1 моль/л. Объёмы от "
        "0,001 до 10 000 мл складываются без поправок.\n\n"
        "На графике меняется только объём B. Цвет колб условный. Идеальная модель использует "
        "концентрации. Модель Дэвиса приближённо учитывает активности ионов по молярной ионной "
        "силе.\n\n"
        "Теплообмен, газы, осадки, окислительно-восстановительные реакции и комплексообразование не "
        "учитываются.\n\n"
        "Это расчёт для сравнения растворов. Он не подтверждает совместимость веществ или "
        "безопасность смешивания. Для реальных проб нужна отдельная проверка."
    ): (
        "The model calculates the equilibrium of two aqueous solutions at 25 °C. It accounts for "
        "water self-ionization, all acid dissociation steps and charge balance. Solute "
        "concentrations range from 10⁻⁷ to 0.1 mol/L. Volumes range from 0.001 to 10,000 mL and are "
        "assumed to be additive.\n\n"
        "Only the volume of B varies along the curve. The flask colors are illustrative. The ideal "
        "model uses concentrations. The Davies model estimates ion activities from the ionic "
        "strength in mol/L.\n\n"
        "The calculation excludes heat transfer, gases, precipitation, redox reactions and complex "
        "formation.\n\n"
        "Use the model to compare solutions. It cannot confirm chemical compatibility or safe "
        "mixing. Real samples require separate assessment."
    ),
    (
        "Для расчёта навески укажите формулу вещества с учётом кристаллизационной воды, конечную "
        "молярность и объём готового раствора. Чистота — массовая доля указанного вещества в "
        "процентах.\n\n"
        "При разбавлении объём в результате относится к исходному раствору. Конечный объём задаётся "
        "независимо.\n\n"
        "В титровании задайте стехиометрические коэффициенты из уравнения реакции. Не подменяйте "
        "объём в точке эквивалентности объёмом при pH 7."
    ): (
        "To calculate sample mass, enter the formula including any water of crystallization, the "
        "target molarity and the final solution volume. Purity is the mass percentage of the "
        "specified compound.\n\n"
        "For dilution, the result is the volume of stock solution needed. Enter the final volume "
        "separately.\n\n"
        "For titration, use the stoichiometric coefficients from the balanced reaction equation. "
        "The equivalence point does not necessarily occur at pH 7."
    ),
    "Раствор ": "Solution ",
    "Молярность, моль/л": "Molarity, mol/L",
    "Объём, мл": "Volume, mL",
    "Чистая вода": "Pure water",
    "Раствор {0}. {1}": "Solution {0}. {1}",
    "Итог": "Result",
    "Идеальная модель": "Ideal model",
    "Модель Дэвиса": "Davies model",
    "Модель активностей": "Activity model",
    "Модель и ограничения": "Model and limitations",
    "Состав смеси": "Mixture composition",
    "Сохранить результат и график в CSV": "Save the result and curve data as CSV",
    "Зависимость pH от объёма B": "pH vs. volume of B",
    "Близкая к нейтральной": "Nearly neutral",
    "{0} мл  ·  {1} среда": "{0} mL  ·  {1}",
    "Объём B в точке эквивалентности ≈ {0} мл": "Volume of B at equivalence ≈ {0} mL",
    "Ионная сила выше 0,01 моль/л. Поправки на активности могут заметно изменить pH.": (
        "Ionic strength exceeds 0.01 mol/L. Activity corrections may significantly affect pH."
    ),
    "Модель не учитывает активности ионов, газообмен и изменение объёма.": (
        "The model ignores ion activities, gas exchange and volume changes on mixing."
    ),
    "Поправка Дэвиса приближённая. При такой ионной силе погрешность может быть существенной.": (
        "The Davies correction is approximate. At this ionic strength, the error may be significant."
    ),
    "Модель Дэвиса приближённо учитывает активности ионов. Газообмен исключён.": (
        "The Davies model estimates ion activities and excludes gas exchange."
    ),
    " Цвет колб условный.": " The flask colors are illustrative.",
    "{0}    {1}   ·   {2} мл": "{0}    {1}   ·   {2} mL",
    "   ·   {0} моль/л": "   ·   {0} mol/L",
    "Модель": "Model",
    "Дэвиса": "Davies",
    "Идеальная": "Ideal",
    "pH при 25 °C": "pH at 25 °C",
    "Общий объём": "Total volume",
    " мл": " mL",
    "Ионная сила": "Ionic strength",
    " моль/л": " mol/L",
    "Равновесные концентрации": "Equilibrium concentrations",
    (
        "H⁺ обозначает гидратированный протон. Остаток баланса зарядов |Σ zᵢcᵢ| = {0} моль/л. Число "
        "знаков отражает точность вычисления в рамках модели."
    ): (
        "H⁺ represents a hydrated proton. The charge balance residual is |Σ zᵢcᵢ| = {0} mol/L. The "
        "digits shown reflect the numerical precision of the calculation within this model."
    ),
    "Экспорт расчёта": "Export calculation",
    "Расчёт сохранён": "Calculation saved",
    "Не удалось записать файл CSV": "Could not write the CSV file",
    "Не удалось сохранить файл CSV": "Could not save the CSV file",
    "Формула": "Formula",
    "Концентрация, моль/л": "Concentration, mol/L",
    "Конечный объём, мл": "Final volume, mL",
    "Чистота, %": "Purity, %",
    "Разбавление": "Dilution",
    "Исходная концентрация, моль/л": "Stock concentration, mol/L",
    "Конечная концентрация, моль/л": "Final concentration, mol/L",
    "Титрование": "Titration",
    "Титрант, моль/л": "Titrant concentration, mol/L",
    "Титрант в точке эквивалентности, мл": "Titrant volume at equivalence, mL",
    "Объём пробы, мл": "Sample volume, mL",
    "Коэффициент пробы, ν₁": "Analyte coefficient, ν₁",
    "Коэффициент титранта, ν₂": "Titrant coefficient, ν₂",
    "Тип расчёта": "Calculation type",
    "Задача": "Calculation",
    "О расчётах": "About these calculations",
    "Копировать результат": "Copy result",
    "Результат скопирован": "Result copied",
    "Теоретическая навеска": "Theoretical sample mass",
    " г": " g",
    "m = cVM / w\nM = {0} г/моль": "m = cVM / w\nM = {0} g/mol",
    (
        "V — конечный объём в литрах, w — массовая доля от 0 до 1. Используйте фактическую формулу, "
        "включая воду кристаллизации. Расчёт не проверяет существование вещества и его "
        "растворимость."
    ): (
        "V is the final volume in liters. The mass fraction w ranges from 0 to 1. Include any water "
        "of crystallization in the formula. The calculator does not check whether the compound "
        "exists or dissolves."
    ),
    "Объём исходного раствора": "Stock solution volume",
    (
        "V₂ обозначает объём готового раствора. Формула предполагает сохранение количества "
        "растворённого вещества при разбавлении."
    ): (
        "V₂ is the final solution volume. The equation assumes that the amount of solute stays "
        "constant during dilution."
    ),
    "Концентрация в пробе": "Analyte concentration",
    (
        "Индекс 1 относится к пробе, индекс 2 — к титранту. Расчёт предполагает одну количественную "
        "реакцию с известной стехиометрией и установленную точку эквивалентности."
    ): (
        "Subscript 1 refers to the analyte and 2 to the titrant. The calculation assumes one "
        "reaction that goes to completion, known stoichiometry and an established equivalence point."
    ),
    "Проверьте ввод": "Check your input",
    "M = {0} г/моль": "M = {0} g/mol",
    # Sample mass, dilution and titration
    "Длина формулы должна быть от 1 до 128 символов.": (
        "Enter a formula between 1 and 128 characters long."
    ),
    "Проверьте символы в формуле и регистр букв.": (
        "Check the element symbols and capitalization in the formula."
    ),
    "Вложенные скобки не поддерживаются.": "Nested parentheses are not supported.",
    "Лишняя скобка или пустая группа.": "Unexpected closing parenthesis or empty group.",
    "Индекс допустим только после элемента или группы.": "A subscript must follow an element or group.",
    "Нет стандартной атомной массы для «{0}».": "No standard atomic weight is available for “{0}”.",
    "Укажите целый индекс от 1 до 9999 без ведущих нулей.": (
        "Enter a whole-number subscript from 1 to 9999 without leading zeros."
    ),
    "Не хватает закрывающей скобки.": "Missing closing parenthesis.",
    "Для кристаллогидрата укажите воду в виде ·H₂O или ·5H₂O.": (
        "For a hydrate, include water in the form ·H₂O or ·5H₂O."
    ),
    "{0} должна быть больше 0 и не превышать {1} {2}.": (
        "{0} must be greater than 0 and no more than {1} {2}."
    ),
    "Конечный объём должен быть больше 0 и не превышать 1 000 000 мл.": (
        "Final volume must be greater than 0 and no more than 1,000,000 mL."
    ),
    "Результат выходит за пределы числового диапазона.": (
        "The result is outside the supported numeric range."
    ),
    "моль/л": "mol/L",
    "Чистота": "Purity",
    "Исходная концентрация": "Stock concentration",
    "Конечная концентрация": "Final concentration",
    "При разбавлении конечная концентрация не может превышать исходную.": (
        "Dilution cannot raise the concentration above the stock concentration."
    ),
    "Нужны числовые концентрации, объёмы и коэффициенты.": (
        "Enter numbers for the concentrations, volumes and coefficients."
    ),
    "Нужны положительные объёмы до 10⁶ мл и концентрация до 20 моль/л.": (
        "Enter positive volumes up to 10⁶ mL and a positive concentration up to 20 mol/L."
    ),
    "Введите целые коэффициенты уравнения от 1 до 100.": (
        "Enter whole-number reaction coefficients from 1 to 100."
    ),
    # Equilibrium and numerical checks
    "Введите число, например 0,01 или 1e-2.": "Enter a number such as 0.01 or 1e-2.",
    "Число вне допустимого диапазона.": "The number is outside the allowed range.",
    "Вещество не входит в модель смешивания.": "The mixing model does not support this substance.",
    "Нужны числовые концентрации и объёмы.": "Enter numbers for concentrations and volumes.",
    "Объём каждого раствора должен быть от 0,001 до 10 000 мл.": (
        "Each solution volume must be between 0.001 and 10,000 mL."
    ),
    "Для воды концентрация растворённого вещества должна быть нулевой.": (
        "The solute concentration must be zero for pure water."
    ),
    "Введите концентрацию от 10⁻⁷ до 0,1 моль/л.": "Enter a concentration between 10⁻⁷ and 0.1 mol/L.",
    "Неизвестный электролит.": "Unknown electrolyte.",
    "Не выполнен баланс зарядов. Результат скрыт.": "Charge balance failed. The result has been hidden.",
    "Ионная сила вне принятого диапазона модели Дэвиса.": (
        "Ionic strength is outside the range supported by the Davies model."
    ),
    "Не удалось согласовать ионную силу с коэффициентами активности.": (
        "Ionic strength and activity coefficients did not converge."
    ),
    "Разбавление водой": "Dilution with water",
    "Одинаковое вещество": "Same solute",
    "Перенос протона": "Proton transfer",
    "Нейтрализация": "Neutralization",
    "Первая ступень": "First dissociation step",
    "Баланс зарядов": "Charge balance",
    # Sections and model validation
    "Смешивание": "Mixing",
    "Кислоты": "Acids",
    "Основания": "Bases",
    "Цвет солей": "Salt colors",
    "Нагревание": "Heating",
    "Концентрация должна быть в интервале (0, 1] моль/л": (
        "Concentration must be greater than 0 and no more than 1 mol/L"
    ),
    "Неполные данные о ступенях диссоциации": "Incomplete dissociation data",
    "Неизвестный раздел": "Unknown section",
    # pH curve
    "Некорректные данные для графика pH": "Invalid pH curve data",
    "Текущий объём отсутствует на графике": "The current volume is missing from the curve",
    "{0} мл  ·  pH {1}": "{0} mL  ·  pH {1}",
    "Зависимость pH от объёма раствора B": "pH vs. volume of solution B",
    "Объём раствора B, мл": "Volume of solution B, mL",
    "Объём B, мл": "Volume of B, mL",
    # Favorites file
    "Не удалось прочитать файл избранного": "Could not read the favorites file",
    "Слишком большой файл избранного": "The favorites file is too large",
    # Application startup
    "Нужен Python версии 3.11 или новее.": "Python 3.11 or later is required.",
    (
        "Не удалось загрузить графические библиотеки. {0}\n"
        "Fedora — sudo dnf install python3-gobject python3-cairo gtk4 libadwaita"
    ): (
        "Could not load the graphics libraries. {0}\n"
        "On Fedora, run sudo dnf install python3-gobject python3-cairo gtk4 libadwaita"
    ),
    "Для запуска нужны GTK 4.16+ и Libadwaita 1.6+.": (
        "GTK 4.16 or later and Libadwaita 1.6 or later are required."
    ),
}
