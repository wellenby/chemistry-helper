"""Bilingual stock selection for the two inputs."""

from __future__ import annotations

from gi.repository import Adw, Gtk, Pango

from .calculators import brief, field
from .i18n import local, tr
from .mixing import parse_number
from .model import CATALOG, normalized, pretty
from .stocks import STOCK_MAP
from .widgets import box, dialog_signal, label, scroll, styled, weak_callback


def find_stocks(query="", kind=None):
    if len(query) > 160:
        return []
    text = normalized(query)
    matches = []
    for item in STOCK_MAP.values():
        if kind and item.kind != kind:
            continue
        name = local(item.ru, item.en)
        keys = [item.formula, item.en, item.ru]
        if item.key in CATALOG:
            keys.append(CATALOG[item.key].name)
        keys = [normalized(s) for s in keys]
        if any(text in word for word in keys):
            rank = 0 if text in keys else 1 if any(s.startswith(text) for s in keys) else 2
            matches.append((rank, name.casefold(), item.key))
    return [STOCK_MAP[k] for _, _, k in sorted(matches)]


def choose(window, target):
    title = local("Раствор ", "Solution ") + target
    dialog = Adw.Dialog(title=title, content_width=525, content_height=630)
    toolbar = Adw.ToolbarView()
    toolbar.add_top_bar(Adw.HeaderBar())
    controls = box(True, 10, margin_top=4, margin_bottom=12, margin_start=16, margin_end=16)
    search = Gtk.SearchEntry(placeholder_text=local("Формула или название", "Formula or name"))
    controls.append(search)
    line = box(False, 8)
    kind = Gtk.DropDown.new_from_strings(
        [
            local("Все вещества", "All substances"),
            tr("Кислоты"),
            tr("Основания"),
            tr("Соли"),
            local("Другие", "Other"),
        ]
    )
    line.append(kind)
    count = label("", "muted", hexpand=True, xalign=1)
    line.append(count)
    controls.append(line)
    toolbar.add_top_bar(controls)
    listing = styled(Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE), "boxed-list", "matches")
    scroller = scroll(listing)
    toolbar.set_content(scroller)
    dialog.set_child(toolbar)
    current = []

    def send(item):
        dialog.close()
        window.lab.set_stock(target, item.key)

    def update(*_):
        pairs = (None, "acid", "base", "salt", "other")
        current[:] = find_stocks(search.get_text(), pairs[kind.get_selected()])
        count.set_label(local("Найдено ", "Matches ") + str(len(current)))
        listing.remove_all()
        scroller.get_vadjustment().set_value(0)
        for item in current:
            row = Gtk.ListBoxRow()
            top = box(False, 12, margin_start=12, margin_end=12, margin_top=11, margin_bottom=11)
            top.append(label(local(item.ru, item.en), wrap=True, hexpand=True))
            top.append(label(pretty(item.formula), "heading", "action-text"))
            row.set_child(top)
            listing.append(row)

    dialog_signal(dialog, listing, "row-activated", lambda _, row: send(current[row.get_index()]))
    dialog_signal(dialog, kind, "notify::selected", update)
    dialog_signal(dialog, search, "search-changed", update)

    def submit(*_):
        update()
        if current:
            send(current[0])

    dialog_signal(dialog, search, "activate", submit)
    dialog_signal(dialog, search, "stop-search", lambda *_: dialog.close())
    update()
    dialog.set_focus(search)
    dialog.present(window)


class InputCard(Gtk.Box):
    def __init__(self, lab, symbol, key, initial):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=14, vexpand=False)
        styled(self, "card", "stock")
        self.symbol = symbol
        self.key = key
        self.held = brief(initial)
        row = box(False, 9)
        row.append(label(symbol, "initial", symbol.lower(), valign=Gtk.Align.CENTER))
        self.chemical = label("", "stock-name", hexpand=True, wrap=True)
        self.chemical.set_lines(2)
        self.chemical.set_ellipsize(Pango.EllipsizeMode.END)
        row.append(self.chemical)
        items = box(False, 6)
        self.formula = label("", "heading")
        items.append(self.formula)
        items.append(Gtk.Image(icon_name="pan-down-symbolic"))
        self.pick = Gtk.Button(child=items, valign=Gtk.Align.CENTER)
        window = lab.window
        self.pick.connect("clicked", lambda *_: choose(window, symbol))
        row.append(self.pick)
        self.append(row)
        values = box(False, 12, homogeneous=True)
        left, self.conc = field("Молярность, моль/л", self.held)
        right, self.volume = field("Объём, мл", "25")
        values.append(left)
        values.append(right)
        values.set_vexpand(True)
        self.append(values)
        self.select(key)
        refresh = weak_callback(lab.refresh)
        for entry in (self.conc, self.volume):
            entry.connect("changed", lambda _: refresh())

    def select(self, key, concentration=None):
        item = STOCK_MAP[key]
        if self.key != "water":
            self.held = self.conc.get_text()
        self.key = key
        title = local(item.ru, item.en)
        self.chemical.set_label(title.partition(" — ")[0])
        self.chemical.set_tooltip_text(title)
        self.formula.set_label(pretty(item.formula))
        self.pick.set_tooltip_text(local("Выбрать вещество", "Choose a substance"))
        self.pick.update_property([Gtk.AccessibleProperty.LABEL], [self.symbol + " · " + title])
        self.conc.set_sensitive(key != "water")
        if key == "water":
            self.conc.set_text("0")
        else:
            self.conc.set_text(brief(concentration, 12) if concentration is not None else self.held)

    def read(self):
        try:
            return self.key, parse_number(self.conc.get_text()), parse_number(self.volume.get_text())
        except ValueError as exc:
            raise ValueError(local("Раствор ", "Solution ") + self.symbol + ". " + str(exc)) from exc
