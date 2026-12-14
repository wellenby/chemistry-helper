"""The application window, filter pages and local catalogue."""

from __future__ import annotations

from pathlib import Path
from weakref import proxy

from gi.repository import Adw, Gio, GLib, Gtk

from . import APP_ID, VERSION
from .art import Art, watch_style
from .calculators import CALC_INFO, Calculations, brief
from .english_data import EN_DATA, EN_NAMES
from .i18n import en, local, native_language, tr
from .lab import Lab
from .model import (
    ALIASES,
    BANDS,
    CATALOG,
    INITIAL,
    SOLUBILITY,
    SUB,
    TITLES,
    Criteria,
    Reagent,
    concentration_label,
    normalized,
    num,
    ph,
    pretty,
    search,
    select,
)
from .phases import PHASES
from .preparation import molar_mass
from .stocks import STOCK_MAP, Stock
from .storage import Favorites, Preferences
from .widgets import (
    ScaleCard,
    Selectors,
    box,
    button,
    comparison,
    dialog_signal,
    hero,
    label,
    scroll,
    styled,
    weak_callback,
)

NAME = "Chemistry Helper"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
LIBRARY = STOCK_MAP | CATALOG
SCHEMES = {
    "system": Adw.ColorScheme.DEFAULT,
    "light": Adw.ColorScheme.FORCE_LIGHT,
    "dark": Adw.ColorScheme.FORCE_DARK,
}


def _name(item):
    return local(item.ru, item.en) if isinstance(item, Stock) else tr(item.name)


def _symbol(item):
    kind = getattr(item, "kind", "salt")
    return kind if kind in ("acid", "base") else "logo" if kind == "other" else "color"


def _index(item):
    """Keep both names for entries shared by the library and solution model."""
    names = [item.formula, item.key]
    if item.key in CATALOG:
        alias = ALIASES.get(item.key, "")
        names.extend((item.name, EN_NAMES[item.key], alias, *EN_DATA.get(alias, "").split(",")))
    stock = STOCK_MAP.get(item.key)
    if stock:
        names.extend((stock.ru, stock.en))
        names.extend(name.replace("(III)", "").replace("(II)", "") for name in (stock.ru, stock.en))
    return tuple(normalized(s) for s in names if s)


_INDEX = {key: _index(item) for key, item in LIBRARY.items()}


def find_all(query):
    """Return unique, language-aware matches across both catalogs."""
    text = normalized(query)
    if not text:
        return sorted(LIBRARY.values(), key=lambda item: _name(item).casefold())
    matches = []
    for key, terms in _INDEX.items():
        if any(text in term for term in terms):
            rank = 0 if text in terms else 1 if any(t.startswith(text) for t in terms) else 2
            matches.append((rank, LIBRARY[key]))
    matches.sort(key=lambda pair: (pair[0], _name(pair[1]).casefold()))
    return [item for _, item in matches]


MODEL_INFO = (
    "В модели одно вещество растворено в чистой воде при 25 °C. "
    "Для каждой концентрации программа рассчитывает равновесие с учётом всех "
    "указанных ступеней диссоциации и ионизации воды.\n\n"
    "Активности ионов приближённо заменены концентрациями. Примеси, буферы и "
    "поглощение CO₂ из воздуха в расчёт не входят. Интервалы включают обе границы "
    "после округления pH до сотых.\n\n"
    "Разные вещества могут давать одинаковый pH. Результаты помогают сравнивать "
    "вещества из справочника и не устанавливают состав реального образца."
)
SALT_INFO = (
    "Для воды при 20–25 °C принята учебная шкала растворимости.\n\n"
    "Растворимые — более 0,1 моль/л.\nМалорастворимые — от 0,01 до 0,1 моль/л.\n"
    "Практически нерастворимые — менее 0,01 моль/л. Для них цвет раствора не указан.\n\n"
    "Оттенки условны и зависят от концентрации, освещения и формы кристаллов. "
    "При нагревании показан цвет твёрдого остатка на указанной стадии превращения. "
    "Раздел предназначен для изучения свойств по справочным данным."
)


def set_star(widget, saved):
    widget.set_icon_name("starred-symbolic" if saved else "non-starred-symbolic")
    widget.set_tooltip_text(tr("Убрать из избранного") if saved else tr("В избранное"))
    (widget.add_css_class if saved else widget.remove_css_class)("favorite")


class FilterPage(Gtk.Box):
    def __init__(self, window, section):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=22)
        page = proxy(self)
        self.window = window
        self.section = section
        self.index = 0
        self.items = []
        self.append(hero(section))
        self.columns = box(False, 24, homogeneous=True)
        self.append(self.columns)
        left = box(True, 10)
        right = box(True, 10)
        self.columns.append(left)
        self.columns.append(right)
        head = box(False, 6)
        head.append(label(tr("Параметры"), "heading", "block-title", hexpand=True))
        reset = styled(
            Gtk.Button(label=tr("Сбросить"), tooltip_text=tr("Снять ограничения подбора")),
            "flat",
            "action-text",
        )
        reset.connect("clicked", lambda _: page.reset())
        head.append(reset)
        left.append(head)
        self.filters = Selectors(
            section, INITIAL.get(section, Criteria()), weak_callback(self.filter_changed)
        )
        left.append(self.filters)

        head = box(False, 4)
        head.append(label(tr("Результат"), "heading", "block-title", hexpand=True))
        self.counter = label("", "muted", "numeric")
        count_box = box(False, 4)
        count_box.append(self.counter)
        count_box.append(Gtk.Image(icon_name="pan-down-symbolic", pixel_size=12))
        self.matches = styled(
            Gtk.Button(child=count_box, tooltip_text=tr("Показать все совпадения")), "flat"
        )
        self.matches.connect("clicked", lambda *_: window.find(page.items))
        head.append(self.matches)
        self.prev = button("go-previous-symbolic", tr("Предыдущее вещество"), lambda: page.step(-1))
        self.next = button("go-next-symbolic", tr("Следующее вещество"), lambda: page.step(1))
        head.append(self.prev)
        head.append(self.next)
        right.append(head)
        self.result = styled(Gtk.Stack(vexpand=True, vhomogeneous=False, hhomogeneous=False), "card")
        right.append(self.result)
        card = box(True, 7, "result")
        self.result.add_named(card, "result")
        top = box(False, 3)
        self.formula = label("", "formula", hexpand=True, selectable=True, wrap=True)
        top.append(self.formula)
        top.append(button("edit-copy-symbolic", tr("Копировать формулу"), weak_callback(self.copy_formula)))
        self.star = button("non-starred-symbolic", tr("В избранное"), weak_callback(self.favorite))
        top.append(self.star)
        card.append(top)
        self.name = label("", "compound", wrap=True, selectable=True)
        card.append(self.name)
        self.note = label("", "body-note", wrap=True, vexpand=True, yalign=0)
        card.append(self.note)
        mass = box(False, 5, "mass-line")
        mass.append(label(tr("Молярная масса"), "muted", hexpand=True, wrap=True))
        self.mass = label("", "heading", selectable=True)
        mass.append(self.mass)
        card.append(mass)
        detail = styled(Gtk.Button(halign=Gtk.Align.START), "flat", "action-text", "details")
        link = box(False, 5)
        link.append(label(tr("Подробнее")))
        link.append(Gtk.Image(icon_name="go-next-symbolic", pixel_size=14))
        detail.set_child(link)
        detail.connect("clicked", lambda _: window.details(page.item, page.concentration))
        card.append(detail)
        empty = box(True, 9, "empty", valign=Gtk.Align.CENTER)
        empty.append(Gtk.Image(icon_name="system-search-symbolic", pixel_size=28))
        empty.append(label(tr("Нет совпадений"), "heading", xalign=0.5))
        empty.append(
            label(
                tr("Измените параметры или сбросьте фильтры."),
                "muted",
                wrap=True,
                xalign=0.5,
                justify=Gtk.Justification.CENTER,
            )
        )
        self.result.add_named(empty, "empty")
        self.bottom = box(True)
        self.append(self.bottom)
        self.scale = None
        if section in BANDS:
            self.scale = ScaleCard(lambda: window.info(tr("Расчёт pH"), tr(MODEL_INFO)))
            self.bottom.append(self.scale)
        self.filter_changed()

    @property
    def item(self):
        return self.items[self.index] if self.items else None

    @property
    def concentration(self):
        return self.filters.criteria().concentration

    def reset(self):
        self.filters.set_criteria(Criteria(concentration=self.concentration))

    def filter_changed(self):
        old = self.item
        self.items = select(self.section, self.filters.criteria())
        self.index = self.items.index(old) if old in self.items else 0
        self.render()

    def step(self, delta):
        if self.items:
            self.index = (self.index + delta) % len(self.items)
            self.render()

    def reveal(self, item):
        if item not in self.items:
            self.reset()
        self.index = self.items.index(item)
        self.render()

    def copy_formula(self):
        if self.item:
            self.window.copy(self.item)

    def favorite(self):
        if self.item:
            self.window.toggle(self.item)

    def sync_star(self):
        if self.item:
            set_star(self.star, self.item.key in self.window.favorites.keys)

    def render(self):
        item = self.item
        count = len(self.items)
        self.counter.set_label(tr("{0} из {1}", self.index + 1, count) if item else "0")
        self.matches.set_sensitive(count > 0)
        for arrow in (self.prev, self.next):
            arrow.set_sensitive(count > 1)
        if self.scale:
            self.scale.update_value(ph(item, self.concentration) if item else None)
        else:
            old = self.bottom.get_first_child()
            if old:
                self.bottom.remove(old)
            if item:
                self.bottom.append(comparison(self.section, item))
        self.result.set_visible_child_name("result" if item else "empty")
        if not item:
            return
        text = pretty(item.formula)
        self.formula.set_label(text)
        (self.formula.add_css_class if len(text) > 8 else self.formula.remove_css_class)("long")
        self.name.set_label(tr(item.name))
        self.mass.set_label(num(molar_mass(item.formula), 3) + tr(" г/моль"))
        note = tr(item.note)
        if self.section == "heat":
            note = tr(item.heat_note)
        if self.section == "sol":
            note = tr(SOLUBILITY[item.solubility]) + tr(" соль. ") + note
        self.note.set_label(note)
        self.sync_star()


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=NAME, default_width=1200, default_height=900)
        self.set_size_request(368, 420)
        self.preferences = Preferences()
        self.language, self.theme = self.preferences.language, self.preferences.theme
        native_language(self.language)
        style = Adw.StyleManager.get_default()
        style.set_color_scheme(SCHEMES[self.theme])
        self.favorites = Favorites(Path(GLib.get_user_data_dir()) / APP_ID / "favorites.json")
        self._actions()
        self._build("mix")
        self.connect("close-request", self._closing)
        watch_style(self, Window.on_style, "dark", "high-contrast")
        self.on_style()
        if self.favorites.error:
            self.toast(tr("Не удалось прочитать избранное. Файл сохранён без изменений."))
        if self.preferences.error:
            self.toast(local("Не удалось прочитать настройки", "Could not load preferences"))

    def _closing(self, *_):
        self.lab.cancel()
        return False

    def _build(self, section):
        # A fresh bin scopes all breakpoints to this set of translated widgets.
        self.overlay = Adw.ToastOverlay()
        self.split = Adw.OverlaySplitView(
            min_sidebar_width=236, max_sidebar_width=236, sidebar_width_unit=Adw.LengthUnit.SP
        )
        self.layout = Adw.BreakpointBin(child=self.split, width_request=1, height_request=1)
        self.overlay.set_child(self.layout)
        self.buttons = {}
        self.pages = {}
        self.section = ""
        self._sidebar()
        self._main()
        self.show_page(section)
        self._layout()
        self.set_content(self.overlay)

    def _retranslate(self):
        section = self.section
        sidebar = self.split.get_show_sidebar() and not self.split.get_collapsed()
        lab = self.lab.save_state()
        calc = [[entry.get_text() for entry in row] for row in self.calc.entries]
        selected = self.calc.selector.get_selected()
        filters = {k: (page.filters.criteria(), page.item) for k, page in self.pages.items()}
        self.lab.cancel()
        native_language(self.language)
        self._build(section)
        self.split.set_show_sidebar(sidebar)
        self.lab.restore_state(lab)
        for i, row in enumerate(calc):
            for j, text in enumerate(row):
                if i or j:  # Keep the hydrate separator in the formula intact.
                    text = text.replace(",", ".") if en() else text.replace(".", ",")
                self.calc.entries[i][j].set_text(text)
        self.calc.selector.set_selected(selected)
        for key, (criteria, item) in filters.items():
            page = self.pages[key]
            page.filters.set_criteria(criteria)
            if item:
                page.reveal(item)
        return False

    def _preference_changed(self, action, state):
        kind, value = action.get_name(), state.get_string()
        allowed = Preferences.LANGUAGES if kind == "language" else Preferences.THEMES
        if self.get_visible_dialog() or value not in allowed or action.get_state().equal(state):
            return
        action.set_state(state)
        if kind == "theme":
            self.theme = value
            Adw.StyleManager.get_default().set_color_scheme(SCHEMES[value])
        else:
            self.language = value
            # Let the active popover release its focus before rebuilding the sidebar.
            GLib.idle_add(self._retranslate)
        try:
            self.preferences.save(self.language, self.theme)
        except OSError:
            GLib.idle_add(self.toast, local("Не удалось сохранить настройки", "Could not save preferences"))

    def on_style(self, *_):
        style = Adw.StyleManager.get_default()
        for cls, condition in (("dark", style.get_dark()), ("contrast", style.get_high_contrast())):
            (self.add_css_class if condition else self.remove_css_class)(cls)

    def _layout(self):
        # Adwaita's sp unit follows the desktop text scale.
        def bp(limit, pairs):
            point = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(f"max-width: {limit}sp"))
            for obj, prop, value in pairs:
                point.add_setter(obj, prop, value)
            self.layout.add_breakpoint(point)

        # Only the last matching window breakpoint is active.
        collapsed = [(self.split, "collapsed", True)]
        bp(990, collapsed)
        boxes = [page.columns for page in self.pages.values()] + [
            self.lab.columns,
            self.lab.results,
            self.lab.topbar,
            self.calc.columns,
        ]
        column = [(pair, "orientation", Gtk.Orientation.VERTICAL) for pair in boxes]
        column.extend((pair, "homogeneous", False) for pair in boxes)
        bp(760, collapsed + column)
        bp(
            540,
            collapsed
            + column
            + [
                (self.body, "margin-start", 14),
                (self.body, "margin-end", 14),
                (self.title_label, "visible", False),
            ],
        )
        self.split.connect("notify::collapsed", self._collapsed)

    def _collapsed(self, split, *_):
        split.set_show_sidebar(not split.get_collapsed())

    def _sidebar(self):
        side = styled(Adw.ToolbarView(), "side")
        self.split.set_sidebar(side)
        bar = Adw.HeaderBar(show_end_title_buttons=False)
        bar.set_title_widget(Gtk.Box())
        brand = box(False, 8, "brand")
        brand.append(Art("logo", 32))
        brand.append(label(NAME, "brand-name"))
        bar.pack_start(brand)
        side.add_top_bar(bar)
        body = box(True, 0)
        side.set_content(scroll(body))
        for title, entries in [
            (tr("Лаборатория"), ("mix", "calc")),
            (tr("Растворы"), ("acid", "base")),
            (tr("Соли"), ("color", "heat", "sol")),
            ("", ("saved",)),
        ]:
            if title:
                body.append(label(title, "section-title", "heading"))
            else:
                body.append(styled(Gtk.Separator(), "nav-rule"))
            for key in entries:
                row = box(False, 12)
                row.append(Art(key, 28))
                row.append(label(tr(TITLES[key]), "nav-label", hexpand=True))
                if key == "saved":
                    self.badge = label("", "count", valign=Gtk.Align.CENTER)
                    row.append(self.badge)
                b = styled(Gtk.ToggleButton(child=row), "flat", "nav-button")
                if self.buttons:
                    b.set_group(self.buttons["mix"])
                b.connect("clicked", lambda _, k=key: self.show_page(k))
                body.append(b)
                self.buttons[key] = b
        footer = box(True, vexpand=True, valign=Gtk.Align.END, margin_bottom=12, margin_top=20)
        footer.append(Art("shelf", 172))
        body.append(footer)
        self._appearance(side)
        self.update_badge()

    def _appearance(self, side):
        controls = box(False, 6, margin_start=14, margin_end=14, margin_top=10, margin_bottom=14)
        self.languages = Gio.Menu()
        self.languages.append("Русский", "win.language::ru")
        self.languages.append("English", "win.language::en")
        language = box(False, 6)
        language.append(Gtk.Image(icon_name="preferences-desktop-locale-symbolic"))
        language.append(label(self.language.upper(), "heading"))
        language.append(Gtk.Image(icon_name="pan-down-symbolic", pixel_size=12))
        controls.append(
            Gtk.MenuButton(
                child=language,
                menu_model=self.languages,
                has_frame=False,
                tooltip_text=local("Язык", "Language"),
            )
        )
        choices = box(False, 0, "linked", hexpand=True, halign=Gtk.Align.END)
        self.themes = Gio.Menu()
        for key, icon, caption in (
            ("system", "preferences-desktop-display-symbolic", local("Системная", "System")),
            ("light", "weather-clear-symbolic", local("Светлая", "Light")),
            ("dark", "weather-clear-night-symbolic", local("Тёмная", "Dark")),
        ):
            self.themes.append(caption, "win.theme::" + key)
            choice = Gtk.ToggleButton(icon_name=icon, tooltip_text=caption)
            choice.set_action_target_value(GLib.Variant("s", key))
            choice.set_action_name("win.theme")
            choices.append(choice)
        controls.append(choices)
        side.add_bottom_bar(controls)

    def _main(self):
        toolbar = Adw.ToolbarView()
        self.split.set_content(toolbar)
        bar = Adw.HeaderBar()
        self.title_label = Adw.WindowTitle(title=tr("Подбор вещества"))
        bar.set_title_widget(self.title_label)
        bar.pack_start(button("sidebar-show-symbolic", tr("Боковая панель (F9)"), self.toggle_panel))
        menu = Gio.Menu()
        menu.append(tr("Поиск по справочнику"), "win.search")
        menu.append_submenu(local("Язык", "Language"), self.languages)
        menu.append_submenu(local("Тема", "Appearance"), self.themes)
        menu.append(tr("Справка по разделу"), "win.help")
        menu.append(tr("О приложении"), "win.about")
        bar.pack_end(
            Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text=tr("Главное меню"))
        )
        bar.pack_end(button("system-search-symbolic", tr("Найти вещество (Ctrl+F)"), self.find))
        toolbar.add_top_bar(bar)
        self.stack = Gtk.Stack(
            hhomogeneous=False,
            vhomogeneous=False,
            transition_type=Gtk.StackTransitionType.CROSSFADE,
            transition_duration=130,
        )
        self.body = box(True, margin_start=32, margin_end=32, margin_top=14, margin_bottom=32)
        self.body.append(self.stack)
        self.scroller = scroll(Adw.Clamp(child=self.body, maximum_size=1060, tightening_threshold=920))
        toolbar.set_content(self.scroller)
        self.lab = Lab(self)
        self.calc = Calculations(self)
        self.stack.add_named(self.lab, "mix")
        self.stack.add_named(self.calc, "calc")
        for key in TITLES:
            if key not in ("saved", "mix", "calc"):
                self.pages[key] = FilterPage(self, key)
                self.stack.add_named(self.pages[key], key)
        self.saved = box(True, 16)
        self.stack.add_named(self.saved, "saved")

    def _actions(self):
        for key, initial in (("language", self.language), ("theme", self.theme)):
            action = Gio.SimpleAction.new_stateful(
                key, GLib.VariantType.new("s"), GLib.Variant("s", initial)
            )
            action.connect("change-state", self._preference_changed)
            self.add_action(action)
        actions = [
            ("search", self.find, ["<Control>f", "<Control>k"]),
            ("panel", self.toggle_panel, ["F9"]),
            ("help", self.help, ["F1"]),
            ("about", self.about, []),
            ("close", self.close, ["<Control>q", "<Control>w"]),
            ("next", lambda: self.navigate(1), ["<Alt>Right"]),
            ("prev", lambda: self.navigate(-1), ["<Alt>Left"]),
            ("save", self.save_current, ["<Control>d"]),
        ]
        for n, key in enumerate(TITLES, start=1):
            actions.append((f"page-{n}", lambda k=key: self.show_page(k), [f"<Control>{n}"]))
        for name, callback, accelerators in actions:
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, cb=callback: self._invoke(cb))
            self.add_action(action)
            self.get_application().set_accels_for_action("win." + name, accelerators)

    def _invoke(self, cb):
        if not self.get_visible_dialog() or cb == self.close:
            cb()

    def save_current(self):
        if self.section in self.pages:
            self.pages[self.section].favorite()

    def navigate(self, delta):
        if self.section in self.pages:
            self.pages[self.section].step(delta)

    def toggle_panel(self):
        self.split.set_show_sidebar(not self.split.get_show_sidebar())

    def show_page(self, section):
        self.section = section
        self.buttons[section].set_active(True)
        self.stack.set_visible_child_name(section)
        self.title_label.set_title(
            tr("Лаборатория")
            if section in ("mix", "calc")
            else tr("Подбор вещества")
            if section in BANDS
            else tr("Свойства солей")
            if section != "saved"
            else tr("Избранное")
        )
        if section == "saved":
            self.saved_list()
        if self.split.get_collapsed():
            self.split.set_show_sidebar(False)
        self.scroller.get_vadjustment().set_value(0)

    def toast(self, text):
        self.overlay.add_toast(Adw.Toast(title=text, timeout=2))

    def copy(self, item):
        self.get_clipboard().set(item.formula)
        self.toast(tr("Формула скопирована"))

    def update_badge(self):
        n = sum(key in LIBRARY for key in self.favorites.keys)
        self.badge.set_label(str(n))
        self.badge.set_visible(n > 0)

    def toggle(self, item, widget=None):
        try:
            added = self.favorites.toggle(item.key)
        except OSError:
            self.toast(tr("Не удалось сохранить избранное"))
            return
        for page in self.pages.values():
            page.sync_star()
        if widget:
            set_star(widget, added)
        self.update_badge()
        if self.section == "saved":
            self.saved_list()
        self.toast(tr("Добавлено в избранное") if added else tr("Удалено из избранного"))

    def _rows(self, items):
        rows = styled(Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE), "boxed-list")
        for obj in items:
            row = Adw.ActionRow(title=_name(obj), subtitle=pretty(obj.formula), activatable=True)
            row.add_prefix(Art(_symbol(obj), 30))
            star = button(
                "starred-symbolic",
                tr("Убрать из избранного"),
                lambda item=obj: self.toggle(item),
                "favorite",
            )
            row.add_suffix(star)
            row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            row.connect("activated", lambda _, item=obj: self.open_item(item))
            rows.append(row)
        return rows

    def open_item(self, item, dialog=None):
        if item.key not in CATALOG:
            if dialog:
                dialog.connect("closed", lambda *_: self.details(item))
                dialog.close()
            else:
                self.details(item)
            return
        item = CATALOG[item.key]
        if dialog:
            dialog.close()
        if isinstance(item, Reagent):
            key = item.kind
        else:
            key = self.section if self.section in ("color", "sol", "heat") else "color"
            if key == "heat" and item.heated is None:
                key = "color"
        self.show_page(key)
        self.pages[key].reveal(item)

    def saved_list(self):
        while self.saved.get_first_child():
            self.saved.remove(self.saved.get_first_child())
        items = [LIBRARY[k] for k in self.favorites.keys if k in LIBRARY]
        if items:
            self.saved.append(label(tr("Избранное"), "title-1"))
            self.saved.append(self._rows(items))
        else:
            page = Adw.StatusPage(
                title=tr("Здесь появятся избранные вещества"),
                description=tr("Нажмите звезду рядом с формулой, чтобы сохранить вещество."),
            )

            page.set_icon_name("non-starred-symbolic")
            browse = styled(
                Gtk.Button(label=tr("Открыть справочник"), halign=Gtk.Align.CENTER),
                "suggested-action",
                "pill",
            )
            browse.connect("clicked", lambda _: self.find())
            page.set_child(browse)
            self.saved.append(page)

    def find(self, results=None):
        items = None if results is None else tuple(results)
        title = tr("Поиск по справочнику") if results is None else tr("Подходящие вещества")
        dialog = Adw.Dialog(title=title, content_width=510, content_height=570)
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())
        entry = Gtk.SearchEntry(
            placeholder_text=tr("Название или формула"),
            search_delay=70,
            margin_start=16,
            margin_end=16,
            margin_bottom=12,
        )
        toolbar.add_top_bar(entry)
        area = scroll(None)
        toolbar.set_content(area)
        dialog.set_child(toolbar)
        keys = Gtk.StringList.new([])
        factory = Gtk.SignalListItemFactory()

        def bind(_factory, listing):
            item = LIBRARY[listing.get_item().get_string()]
            row = box(False, 12, margin_start=10, margin_end=10, margin_top=7, margin_bottom=7)
            row.append(Art(_symbol(item), 30))
            text = box(True, 2, hexpand=True)
            text.append(label(_name(item), wrap=True))
            text.append(label(pretty(item.formula), "caption", "muted", wrap=True))
            row.append(text)
            row.append(Gtk.Image(icon_name="go-next-symbolic"))
            listing.set_child(row)

        factory.connect("bind", bind)
        rows = styled(
            Gtk.ListView(
                model=Gtk.SingleSelection(model=keys, autoselect=False, can_unselect=True),
                factory=factory,
                single_click_activate=True,
            ),
            "boxed-list",
            "matches",
        )
        dialog_signal(
            dialog, rows, "activate", lambda _, i: self.open_item(LIBRARY[keys.get_string(i)], dialog)
        )

        def matching():
            query = entry.get_text()
            if len(query) > 160:
                return []
            if items is None:
                return find_all(query)
            return search(query, items) if query else items

        def refresh(*_):
            matches = matching()
            if matches:
                keys.splice(0, keys.get_n_items(), [item.key for item in matches])
                if area.get_child() != rows:
                    area.set_child(rows)
            else:
                area.set_child(
                    Adw.StatusPage(
                        title=tr("Ничего не найдено"),
                        description=tr("Попробуйте другое название или формулу."),
                        icon_name="system-search-symbolic",
                    )
                )
            area.get_vadjustment().set_value(0)

        def activate(*_):
            found = matching()
            if found:
                self.open_item(found[0], dialog)

        dialog_signal(dialog, entry, "search-changed", refresh)
        dialog_signal(dialog, entry, "activate", activate)
        dialog_signal(dialog, entry, "stop-search", lambda *_: dialog.close())
        refresh()
        dialog.present(self)
        entry.grab_focus()

    def details(self, item, c=0.001):
        stock = isinstance(item, Stock)
        dialog = Adw.Dialog(
            title=tr("Карточка вещества"), content_width=490, content_height=400 if stock else 580
        )
        toolbar = Adw.ToolbarView()
        bar = Adw.HeaderBar()
        star = button("non-starred-symbolic", tr("В избранное"), None)
        star.connect("clicked", lambda sender: self.toggle(item, sender))
        set_star(star, item.key in self.favorites.keys)
        bar.pack_start(star)
        bar.pack_start(button("edit-copy-symbolic", tr("Копировать формулу"), lambda: self.copy(item)))
        toolbar.add_top_bar(bar)
        body = box(True, 10, "dialog-body")
        body.append(label(pretty(item.formula), "formula", "long", selectable=True, wrap=True))
        body.append(label(_name(item), "title-2", wrap=True, selectable=True))
        if not stock:
            body.append(label(tr(item.note), "body-note", wrap=True))
        actions = box(False, 6, homogeneous=True, margin_top=4, margin_bottom=4)

        def transfer(_, target):
            dialog.close()
            if target == "calc":
                self.calc.selector.set_selected(0)
                self.calc.entries[0][0].set_text(item.formula)
                if isinstance(item, Reagent):
                    self.calc.entries[0][1].set_text(brief(c))
                self.show_page("calc")
            else:
                self.lab.set_stock(target, item.key, concentration=c if isinstance(item, Reagent) else None)
                self.show_page("mix")

        targets = [] if item.key == "water" else [(tr("Навеска"), "calc")]
        if item.key in STOCK_MAP:
            targets.extend([(tr("В раствор A"), "A"), (tr("В раствор B"), "B")])
        for caption, target in targets:
            control = Gtk.Button(label=caption)
            dialog_signal(dialog, control, "clicked", transfer, target)
            actions.append(control)
        body.append(actions)
        group = styled(Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE), "boxed-list")
        body.append(group)
        if stock:
            fields = [(local("Модель раствора", "Solution model"), "MINTEQ v4")]
        elif isinstance(item, Reagent):
            acid = item.kind == "acid"
            title = tr("Основность") if acid else tr("Эквиваленты")
            strength = (
                (tr("Сильная") if item.strong else tr("Слабая"))
                if acid
                else (tr("Сильное") if item.strong else tr("Слабое"))
            )
            fields = [
                (title, str(item.count)),
                (tr("Сила"), strength),
                (tr("pH при ") + concentration_label(c), "≈ " + num(ph(item, c))),
            ]
            for index, value in enumerate((item.pk, *item.steps), start=1):
                if value is not None:
                    fields.append(
                        (
                            ("pKₐ" if acid else "pKᵦ") + str(index).translate(SUB),
                            num(value, 3).rstrip("0").rstrip(".,"),
                        )
                    )
        else:
            fields = [
                (tr("Твёрдая соль"), tr(item.solid).capitalize()),
                (tr("Раствор"), tr(item.solution).capitalize() if item.solution else tr("Нет данных")),
                (tr("Растворимость"), tr(SOLUBILITY[item.solubility])),
            ]
            if item.heated:
                fields.append((tr("После нагревания"), tr(item.heated).capitalize()))
                body.append(label(tr(item.heat_note), "body-note", wrap=True))
        fields.insert(0, (tr("Молярная масса"), num(molar_mass(item.formula), 3) + tr(" г/моль")))
        for title, value in fields:
            if len(value) > 17:
                row = Adw.ActionRow(title=title, subtitle=value)
            else:
                row = Adw.ActionRow(title=title)
                row.add_suffix(label(value, "heading", xalign=1))
            group.append(row)
        if not stock:
            body.append(
                Gtk.LinkButton(uri=item.source, label=tr("Открыть источник данных"), halign=Gtk.Align.START)
            )
        toolbar.set_content(scroll(body))
        dialog.set_child(toolbar)
        dialog.present(self)
        actions.get_first_child().grab_focus()

    def info(self, title, text):
        dialog = Adw.AlertDialog(heading=title, body=text)
        dialog.add_response("ok", tr("Понятно"))
        dialog.set_default_response("ok")
        dialog.set_close_response("ok")
        dialog.present(self)

    def help(self):
        if self.section == "mix":
            self.lab.help()
        elif self.section == "calc":
            self.info(tr("Расчёты"), tr(CALC_INFO))
        elif self.section in ("color", "sol", "heat"):
            self.info(tr("Свойства солей"), tr(SALT_INFO))
        elif self.section == "saved":
            self.info(tr("Избранное"), tr("Нажмите звезду рядом с формулой, чтобы сохранить вещество."))
        else:
            self.info(tr("Подбор вещества"), tr(MODEL_INFO))

    def about(self):
        dialog = Adw.AboutDialog(
            application_name=NAME,
            version=VERSION,
            application_icon=Gtk.Window.get_default_icon_name() or "chemistry-helper",
            developer_name="wellenby",
            copyright="© 2026 wellenby and Chemistry Helper contributors",
            license_type=Gtk.License.MIT_X11,
            comments=tr("Моделирование водных растворов и химический справочник.")
            + "\n\n"
            + local(
                f"PHREEQC 3.9 и MINTEQ v4. В лаборатории {len(STOCK_MAP)} вариантов исходных растворов "
                f"и {len(PHASES)} твёрдых фаз. Расчёт при 5–80 °C без окислительно-восстановительных реакций. "
                "CO₂ может выделяться при расчётном парциальном давлении выше 1 атм. Поглощение из воздуха не учитывается. "
                "Цвета показаны условно.",
                f"PHREEQC 3.9 and MINTEQ v4. The lab supports {len(STOCK_MAP)} stock solutions and "
                f"{len(PHASES)} solid phases at 5–80 °C. Redox reactions are excluded. CO₂ can escape "
                "when its calculated partial pressure exceeds 1 atm. The model excludes uptake from air. Colors are illustrative.",
            ),
        )
        dialog.add_link(
            local("Исходный код IPhreeqc", "IPhreeqc source"),
            "https://github.com/phreeqc-dev/iphreeqc/releases/tag/v3.9.0",
        )
        try:
            notice = (Path(__file__).parent / "native" / "NOTICE").read_text(encoding="utf-8")
        except OSError:
            notice = ""
        if notice:
            dialog.add_legal_section(
                "IPhreeqc 3.9.0 and modified MINTEQ v4",
                "USGS · David L. Parkhurst and C. A. J. Appelo",
                Gtk.License.CUSTOM,
                GLib.markup_escape_text(notice),
            )
        dialog.set_debug_info(
            f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}\n"
            f"Libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}"
        )
        dialog.present(self)
