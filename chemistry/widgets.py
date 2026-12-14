"""Small reusable parts of the native interface."""

from __future__ import annotations

import math
from weakref import WeakMethod

from gi.repository import Adw, Gtk, Pango

from .art import Art, rgb
from .i18n import tr
from .model import BANDS, CONCENTRATIONS, TITLES, Criteria, concentration_label, num, select


def weak_callback(method):
    """A child signal must not keep its parent and all its siblings alive."""
    ref = WeakMethod(method)

    def invoke(*args):
        if (bound := ref()) is not None:
            return bound(*args)

    return invoke


def dialog_signal(dialog, source, signal, callback, *args):
    """Release closures over the dialog and its controls when it closes."""
    handler = source.connect(signal, callback, *args)
    dialog.connect("closed", lambda _: source.disconnect(handler))


def styled(widget, *names):
    for name in names:
        widget.add_css_class(name)
    return widget


def box(vertical=False, spacing=0, *names, **kwargs):
    direction = Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL
    return styled(Gtk.Box(orientation=direction, spacing=spacing, **kwargs), *names)


def label(text="", *names, wrap=False, **kwargs):
    kwargs.setdefault("xalign", 0)
    widget = Gtk.Label(label=text, wrap=wrap, **kwargs)
    if wrap:
        widget.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        widget.set_max_width_chars(28)
    return styled(widget, *names)


def button(icon, hint, callback, *classes):
    b = styled(
        Gtk.Button(icon_name=icon, tooltip_text=hint, valign=Gtk.Align.CENTER), "flat", "circular", *classes
    )
    if callback is not None:
        b.connect("clicked", lambda _: callback())
    return b


def scroll(child):
    return Gtk.ScrolledWindow(child=child, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)


def hero(section):
    subtitles = {
        "mix": "Водные растворы  ·  25 °C",
        "calc": "Навеска, разбавление и титрование",
        "acid": "Подбор по основности, силе и pH раствора",
        "base": "Подбор по числу эквивалентов, силе и pH",
        "color": "Цвет кристаллов и водного раствора",
        "heat": "Цвет соли до и после нагревания",
        "sol": "Растворимость солей в воде при 20–25 °C",
    }
    pane = styled(Gtk.Overlay(overflow=Gtk.Overflow.HIDDEN), "hero")
    pane.set_child(Art(section, 128 if section in ("mix", "calc") else 152, banner=True))
    copy = box(True, 6, "hero-copy", valign=Gtk.Align.CENTER, margin_end=308)
    title = label(tr(TITLES[section]), "hero-heading", wrap=True)
    copy.append(title)
    subtitle = label(tr(subtitles[section]), "hero-subtitle", wrap=True)
    subtitle.set_max_width_chars(42)
    copy.append(subtitle)
    pane.add_overlay(copy)
    pane.set_measure_overlay(copy, False)
    frame = Adw.BreakpointBin(
        child=pane, width_request=1, height_request=128 if section in ("mix", "calc") else 152
    )
    for limit, reserve in ((639, 111), (409, 18)):
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(f"max-width: {limit}px"))
        bp.add_setter(copy, "margin-end", reserve)
        bp.add_setter(title, "name", "small-hero-heading")
        frame.add_breakpoint(bp)
    return frame


def options(section):
    """Produce (key, UI label, sequence of (value, label)) for each selector."""
    if section in BANDS:
        acid = section == "acid"
        count = (
            ["Любая", "Одноосновная", "Двухосновная", "Трёхосновная"] if acid else ["Любое", "Один", "Два"]
        )
        yield (
            "count",
            tr("Основность" if acid else "Эквиваленты"),
            list(zip((None, 1, 2, 3)[: len(count)], map(tr, count), strict=True)),
        )
        yield (
            "strong",
            tr("Сила"),
            [
                (None, tr("Любая")),
                (False, tr("Слабая" if acid else "Слабое")),
                (True, tr("Сильная" if acid else "Сильное")),
            ],
        )
        yield (
            "band",
            tr("Диапазон pH"),
            [(None, tr("Любой"))] + [((lo, hi), f"{lo} – {hi}") for lo, hi in BANDS[section]],
        )
        yield "concentration", tr("Концентрация"), [(v, concentration_label(v)) for v in CONCENTRATIONS]
        return

    def colors(field):
        # Match against the original data keys, localize only the visible labels.
        choices = sorted({getattr(salt, field) or "—" for salt in select(section, Criteria())}, key=tr)
        return [(None, tr("Любой"))] + [
            (c, tr(c).capitalize() if c != "—" else tr("Без данных")) for c in choices
        ]

    sol = [
        (None, tr("Любая")),
        ("soluble", tr("Растворимая")),
        ("slight", tr("Малорастворимая")),
        ("insoluble", tr("Практ. нерастворимая")),
    ]
    if section == "sol":
        yield "solubility", tr("В воде"), sol
    yield "solid", tr("До нагревания" if section == "heat" else "Цвет соли"), colors("solid")
    if section == "heat":
        yield "heated", tr("После нагрева"), colors("heated")
        yield "changed", tr("Смена цвета"), [(None, tr("Неважно")), (True, tr("Да")), (False, tr("Нет"))]
    else:
        yield "solution", tr("Цвет раствора"), colors("solution")
        if section == "color":
            yield "solubility", tr("В воде"), sol


HELP = {
    "count": "Число протонов, которые может отдать одна молекула кислоты",
    "strong": "Сила электролита по первой ступени диссоциации",
    "band": "Обе границы включены. Учитывается pH, округлённый до сотых",
    "concentration": "Количество вещества в одном литре раствора",
    "solid": "Обычный цвет кристаллов, порошка или свежего осадка",
    "solution": "Для практически нерастворимых солей цвет раствора не указан",
    "solubility": "Растворимость в воде при 20–25 °C",
    "heated": "Цвет твёрдого остатка на указанной стадии превращения",
    "changed": "Отличается ли цвет остатка от исходной соли",
}


class Selectors(Gtk.Box):
    def __init__(self, section, initial, changed):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, vexpand=True)
        styled(self, "card", "selectors")
        self.dropdowns = {}
        self._changed = changed
        self._pause = False
        for key, title, choices in options(section):
            if self.dropdowns:
                self.append(styled(Gtk.Separator(), "inset"))
            row = box(False, 10, "select-row", vexpand=True)
            caption = label(title, hexpand=True, wrap=True)
            hint = HELP[key]
            if section == "base" and key == "count":
                hint = "Число ионов OH⁻ на формульную единицу или протонов, принимаемых молекулой"
            caption.set_tooltip_text(tr(hint))
            row.append(caption)
            values, texts = zip(*choices, strict=True)
            combo = Gtk.DropDown.new_from_strings(texts)
            combo.set_selected(values.index(getattr(initial, key)))
            combo.set_valign(Gtk.Align.CENTER)
            combo.update_property([Gtk.AccessibleProperty.LABEL], [title])
            combo.connect("notify::selected", weak_callback(self._notify))
            row.append(combo)
            self.append(row)
            self.dropdowns[key] = (combo, values)

    def criteria(self):
        return Criteria(
            **{k: values[widget.get_selected()] for k, (widget, values) in self.dropdowns.items()}
        )

    def set_criteria(self, criteria):
        self._pause = True
        try:
            for k, (widget, values) in self.dropdowns.items():
                widget.set_selected(values.index(getattr(criteria, k)))
        finally:
            self._pause = False
        self._changed()

    def _notify(self, *_):
        if not self._pause:
            self._changed()


class ScaleCard(Gtk.Box):
    COLORS = (
        "dc4055",
        "f4554d",
        "ff7952",
        "ffab44",
        "ffcf4c",
        "ccdb45",
        "84d263",
        "39ba78",
        "1dbb9e",
        "26bdc6",
        "36a6dd",
        "477fe6",
        "6261e4",
        "874cd4",
        "ad49ba",
    )

    def __init__(self, explain):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        styled(self, "card", "scale-card")
        header = box(False, 10)
        header.append(label(tr("pH раствора"), "heading", "block-title"))
        self.readout = label("", "reading", valign=Gtk.Align.CENTER)
        header.append(self.readout)
        self.medium = label("", "muted", hexpand=True, xalign=1, wrap=True)
        header.append(self.medium)
        header.append(button("dialog-information-symbolic", tr("Как рассчитан pH"), explain))
        self.append(header)
        self.bar = Gtk.DrawingArea(content_height=37)
        self.bar.set_draw_func(weak_callback(self.draw))
        self.append(self.bar)
        marks = box(False, 0, homogeneous=True)
        for i in range(15):
            marks.append(label(str(i), "caption", "muted", xalign=0.5))
        self.append(marks)
        self.value = None

    def update_value(self, value):
        self.value = value
        self.readout.set_label("≈ " + num(value) if value is not None else "—")
        medium = (
            "Кислая"
            if value is not None and value < 7
            else "Щелочная"
            if value is not None and value > 7
            else "Нейтральная"
        )
        self.medium.set_label(tr("{0} среда  ·  25 °C", tr(medium)) if value is not None else "")
        self.bar.queue_draw()

    def draw(self, widget, cr, width, _height):
        step = width / 15
        for i, tone in enumerate(self.COLORS):
            x1, x2 = step * i + 2, step * (i + 1) - 2
            cr.set_source_rgba(*rgb(tone), 1 if self.value is not None else 0.3)
            cr.new_sub_path()
            for x, y, a in [(x2 - 4, 17, -90), (x2 - 4, 25, 0), (x1 + 4, 25, 90), (x1 + 4, 17, 180)]:
                cr.arc(x, y, 4, math.radians(a), math.radians(a + 90))
            cr.close_path()
            cr.fill()
        if self.value is not None:
            marker = (self.value + 0.5) * step
            for radius, color in [(12, "262438"), (9, "ffffff"), (6, self.COLORS[round(self.value)])]:
                cr.arc(marker, 21, radius, 0, math.tau)
                cr.set_source_rgb(*rgb(color))
                cr.fill()


SWATCH = {
    "белый": "ffffff",
    "бесцветный": "e6f4f9",
    "голубой": "58c2ef",
    "синий": "316be5",
    "зелёный": "31a477",
    "светло-зелёный": "a0d99c",
    "розовый": "ef8ebb",
    "тёмно-фиолетовый": "412160",
    "фиолетовый": "8948cc",
    "бурый": "9c5333",
    "чёрный": "24232c",
    "кремовый": "ffeabb",
    "жёлтый": "ffd252",
}


def sample(title, color):
    group = box(False, 12, hexpand=True, halign=Gtk.Align.CENTER)
    if color in SWATCH:
        area = Gtk.DrawingArea(content_width=36, content_height=36)

        def draw(_, cr, width, height):
            cr.arc(width / 2, height / 2, 16, 0, math.tau)
            cr.set_source_rgb(*rgb(SWATCH[color]))
            cr.fill_preserve()
            cr.set_source_rgba(0.36, 0.34, 0.44, 0.42)
            cr.set_line_width(1)
            cr.stroke()

        area.set_draw_func(draw)
        group.append(area)
    words = box(True, 3, valign=Gtk.Align.CENTER)
    words.append(label(tr(title), "muted", wrap=True))
    words.append(label(tr(color).capitalize() if color else tr("Нет данных"), "heading", wrap=True))
    group.append(words)
    return group


def comparison(section, item):
    frame = box(True, 14, "card", "scale-card")
    titles = {"heat": "Цвет твёрдого вещества", "sol": "Водный раствор", "color": "Сравнение цветов"}
    frame.append(label(tr(titles[section]), "block-title", "heading"))
    pair = box(False, 8, homogeneous=True)
    if section == "heat":
        pair.append(sample("До нагревания", item.solid))
        pair.append(sample("После нагревания", item.heated))
    else:
        pair.append(sample("Твёрдая соль", item.solid))
        pair.append(sample("Раствор", item.solution))
    frame.append(pair)
    return frame
