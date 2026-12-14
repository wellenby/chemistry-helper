"""Aqueous workbench. Input, scene, chart and export share the same snapshot."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from weakref import proxy

from gi.repository import Adw, Gio, GLib, Gtk

from . import mixing, thermo
from .art import rgb
from .calculators import brief, line
from .curve import Curve
from .equations import phase_equation
from .i18n import en, local, tr
from .model import num, pretty
from .optics import tone
from .phases import PHASES
from .picker import InputCard
from .preparation import molar_mass
from .scene import Scene
from .stocks import STOCK_MAP
from .widgets import box, button, label, scroll, styled, weak_callback

SOLIDS = {s.name: s for s in PHASES}
EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="aqueous")
EXAMPLES = (
    ("Голубой осадок", "Blue precipitate", "copper-sulfate-pentahydrate", 0.025, "sodium-hydroxide", 0.05),
    ("Выделение CO₂", "CO₂ release", "sodium-bicarbonate", 0.1, "hydrochloric", 0.1),
    ("Фиолетовый комплекс", "Violet complex", "iron-iii-chloride", 0.001, "sodium-salicylate", 0.003),
    ("Осаждение карбоната", "Carbonate precipitation", "calcium-chloride", 0.01, "sodium-carbonate", 0.01),
    ("Нейтрализация", "Neutralization", "acetic", 0.01, "sodium-hydroxide", 0.01),
    ("Чистая вода", "Pure water", "water", 0, "water", 0),
)


def _formula(key):
    return pretty(STOCK_MAP[key].formula)


def _phase(name):
    return pretty(SOLIDS[name].formula.replace(":", "·"))


def _ion(raw):
    if raw == "H2CO3":
        return "CO₂*"
    match = re.search(r"([+-])(\d*)$", raw)
    if not match:
        return pretty(raw)
    sign, charge = match.groups()
    return pretty(raw[: match.start()]) + (charge + sign).translate(
        str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")
    )


def _amount(moles):
    if moles < 1e-5:
        return brief(moles * 1e6, 4) + local(" мкмоль", " µmol")
    return brief(moles * 1e3, 4) + local(" ммоль", " mmol")


def _color_line(key, value, color):
    group = line(key, value)
    if not color:
        return group
    swatch = Gtk.DrawingArea(content_width=16, content_height=16, valign=Gtk.Align.CENTER)

    def draw(_widget, cr, w, h):
        cr.arc(w / 2, h / 2, 6.6, 0, 6.283186)
        cr.set_source_rgb(*rgb(color))
        cr.fill_preserve()
        cr.set_source_rgba(0.15, 0.16, 0.28, 0.22)
        cr.set_line_width(1)
        cr.stroke()

    swatch.set_draw_func(draw)
    group.insert_child_after(swatch, group.get_first_child())
    return group


def _expression(a, b, result):
    if isinstance(result, thermo.Equilibrium):
        if result.gas and "sodium-bicarbonate" in (a, b) and {a, b} & {"hydrochloric", "nitric"}:
            return "HCO₃⁻ + H⁺ ⇌ CO₂↑ + H₂O"
        if result.phases:
            return phase_equation(max(result.phases, key=result.phases.get))
        if "Fe(Salicylate)+" in result.species and result.species["Fe(Salicylate)+"] > 1e-5:
            return "Fe³⁺ + C₇H₄O₃²⁻ ⇌ [Fe(C₇H₄O₃)]⁺"
    if a in mixing.STOCKS and b in mixing.STOCKS:
        return mixing.relation(a, b)[1]
    return "pH = −log₁₀ a(H⁺)"


class Lab(Gtk.Box):
    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        self.window = window
        self.snapshot = None
        self._block = True
        self._serial = 0
        self._timer = None
        self._task = None
        self._top()
        pane = styled(Gtk.Overlay(overflow=Gtk.Overflow.HIDDEN), "hero")
        self.scene = Scene()
        pane.set_child(self.scene)
        scene = self.scene
        self.play = button(
            "media-playback-start-symbolic",
            local("Повторить смешивание", "Replay mixing"),
            lambda: scene.replay(manual=True),
        )
        self.play.remove_css_class("flat")
        self.play.set_halign(Gtk.Align.END)
        self.play.set_valign(Gtk.Align.START)
        self.play.set_margin_top(10)
        self.play.set_margin_end(10)
        pane.add_overlay(self.play)
        self.spinner = Gtk.Spinner(
            halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, width_request=32, height_request=32
        )
        pane.add_overlay(self.spinner)
        self.append(pane)
        self.columns = box(False, 16, homogeneous=True)
        self.a = InputCard(self, "A", EXAMPLES[0][2], EXAMPLES[0][3])
        self.b = InputCard(self, "B", EXAMPLES[0][4], EXAMPLES[0][5])
        for card in (self.a, self.b):
            self.columns.append(card)
        self.append(self.columns)
        self.error = label("", "error", "card", "error-box", wrap=True)
        self.append(self.error)
        self._summary()
        self._block = False
        self.refresh()

    def _top(self):
        lab = proxy(self)
        self.topbar = box(False, 10)
        left = box(False, 14, hexpand=True)
        left.append(label(tr("Смешивание"), "bench-title", wrap=True))
        self.presets = Gtk.MenuButton(label=local("Примеры", "Examples"), valign=Gtk.Align.CENTER)
        pop = Gtk.Popover()
        options = box(True, 2)
        for n, (ru, eng, *_) in enumerate(EXAMPLES):
            btn = styled(Gtk.Button(child=label(local(ru, eng))), "flat")
            btn.connect("clicked", lambda _, index=n: lab.example(index))
            options.append(btn)
        pop.set_child(options)
        self.presets.set_popover(pop)
        left.append(self.presets)
        self.topbar.append(left)
        right = box(False, 8, valign=Gtk.Align.CENTER)
        self.method = Gtk.DropDown.new_from_strings(
            ["PHREEQC", local("Идеальная", "Ideal"), local("Дэвис", "Davies")]
        )
        self.method.set_tooltip_text(tr("Модель активностей"))
        self.method.update_property([Gtk.AccessibleProperty.LABEL], [tr("Модель активностей")])
        self.method.connect("notify::selected", weak_callback(self._method_changed))
        right.append(self.method)
        group = box(False, 0, "linked")
        hint = local("Температура смеси от 5 до 80 °C", "Mixture temperature from 5 to 80 °C")
        self.temp = Gtk.Entry(
            text="25", width_chars=3, max_width_chars=5, max_length=33, xalign=0.5, tooltip_text=hint
        )
        self.temp.update_property([Gtk.AccessibleProperty.LABEL], [hint])
        self.temp.set_input_purpose(Gtk.InputPurpose.NUMBER)
        self.temp.connect("changed", lambda *_: lab.refresh())
        for sign, icon, text in (
            (-1, "list-remove-symbolic", local("Холоднее", "Cooler")),
            (1, "list-add-symbolic", local("Теплее", "Warmer")),
        ):
            if sign > 0:
                group.append(self.temp)
            btn = Gtk.Button(icon_name=icon, tooltip_text=text)
            btn.connect("clicked", lambda _, d=sign: lab._step(d))
            group.append(btn)
        self.temperature = group
        right.append(group)
        right.append(label("°C", "heading"))
        right.append(
            button("dialog-information-symbolic", tr("Модель и ограничения"), weak_callback(self.help))
        )
        self.topbar.append(right)
        self.append(self.topbar)

    def _summary(self):
        lab = proxy(self)
        self.results = box(False, 16, homogeneous=True)
        self.append(self.results)
        self.pending = box(True, 10, margin_top=18, height_request=240)
        self.pending.append(
            label(local("Расчёт равновесия…", "Calculating equilibrium…"), "muted", xalign=0.5)
        )
        self.append(self.pending)
        summary = box(True, 8, "card", "lab-block")
        self.results.append(summary)
        head = box(False, 8)
        self.value = label("", "lab-number", selectable=True, hexpand=True)
        head.append(self.value)
        self.volume = label("", "muted", wrap=True, xalign=1, justify=Gtk.Justification.RIGHT)
        self.volume.set_width_chars(14)
        head.append(self.volume)
        summary.append(head)
        summary.append(styled(Gtk.Separator(), "lab-rule"))
        self.signs = box(True, 9, vexpand=True)
        summary.append(self.signs)
        self.eq = label("", "equation", wrap=True, selectable=True)
        self.eq_title = label("", "muted", "entry-caption", margin_top=4)
        summary.append(self.eq_title)
        summary.append(self.eq)
        actions = box(False, 8, margin_top=6)
        details = styled(Gtk.Button(label=tr("Состав смеси"), hexpand=True), "suggested-action", "primary")
        details.connect("clicked", lambda *_: lab.details())
        actions.append(details)
        self.save = Gtk.Button(tooltip_text=tr("Сохранить результат и график в CSV"))
        save_content = box(False, 7)
        save_content.append(Gtk.Image(icon_name="document-save-symbolic"))
        save_content.append(label("CSV"))
        self.save.set_child(save_content)
        self.save.connect("clicked", lambda *_: lab.export())
        actions.append(self.save)
        summary.append(actions)
        plot = box(True, 7, "lab-block", "card")
        plot.append(label(tr("Зависимость pH от объёма B"), "heading", "block-title", wrap=True))
        self.curve = Curve()
        self.curve.set_content_height(202)
        self.curve.set_vexpand(True)
        plot.append(self.curve)
        self.no_curve = label(
            local(
                "Для части объёмов нет надёжного решения. График недоступен.",
                "Some volumes have no reliable solution. The plot is unavailable.",
            ),
            "muted",
            wrap=True,
        )
        plot.append(self.no_curve)
        self.results.append(plot)
        self.warning = label("", "muted", "warning-note", wrap=True)
        self.append(self.warning)

    def _step(self, delta):
        try:
            t = mixing.parse_number(self.temp.get_text())
        except ValueError:
            t = 25 - delta
        self.temp.set_text(brief(max(5, min(80, t + delta)), 10))

    def _method_changed(self, *_):
        if self._block:
            return
        if self.method.get_selected() and (
            self.a.key not in mixing.STOCKS or self.b.key not in mixing.STOCKS
        ):
            self.method.set_selected(0)
            self.window.toast(
                local("Для этой пары доступен только PHREEQC.", "This combination requires PHREEQC.")
            )
            return
        self.refresh()

    def save_state(self):
        return dict(
            a=(self.a.key, self.a.conc.get_text(), self.a.volume.get_text(), self.a.held),
            b=(self.b.key, self.b.conc.get_text(), self.b.volume.get_text(), self.b.held),
            method=self.method.get_selected(),
            temp=self.temp.get_text(),
        )

    def restore_state(self, state):
        def decimal(text):
            return text.replace(",", ".") if en() else text.replace(".", ",")

        self._block = True
        for card, symbol in ((self.a, "a"), (self.b, "b")):
            key, c, v, held = state[symbol]
            card.select(key)
            card.conc.set_text(decimal(c))
            card.volume.set_text(decimal(v))
            card.held = decimal(held)
        self.method.set_selected(state["method"])
        self.temp.set_text(decimal(state["temp"]))
        self._block = False
        self.refresh()

    def example(self, n):
        self.presets.popdown()
        _, _, a, ca, b, cb = EXAMPLES[n]
        self.restore_state(
            dict(a=(a, str(ca), "25", "0.01"), b=(b, str(cb), "25", "0.01"), method=0, temp="25")
        )

    def set_stock(self, target, key, concentration=None):
        self._block = True
        card = {"A": self.a, "B": self.b}[target]
        card.select(key, concentration)
        if key not in mixing.STOCKS and self.method.get_selected():
            self.method.set_selected(0)
            self.window.toast(
                local("Для этого вещества выбран PHREEQC.", "Switched to PHREEQC for this substance.")
            )
        self._block = False
        self.refresh()

    def cancel(self):
        self._serial += 1
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = None
        if self._task:
            self._task.cancel()
            self._task = None

    def refresh(self):
        if self._block:
            return
        self.cancel()
        self.snapshot = None
        self.play.set_sensitive(False)
        self.scene.set_opacity(0.26)
        self.scene.display("", "", "e0effa", "e0effa", "e0effa", 0.5)
        self.results.set_visible(False)
        self.warning.set_visible(False)
        self.error.set_visible(False)
        self.pending.set_visible(False)
        self.spinner.stop()
        self.curve.set_series([], 0)
        method = self.method.get_selected()
        self.temperature.set_sensitive(method == 0)
        if method and self.temp.get_text() != "25":
            self._block = True
            self.temp.set_text("25")
            self._block = False
        try:
            args = (*self.a.read(), *self.b.read(), mixing.parse_number(self.temp.get_text()))
            thermo.validate(*args)
        except ValueError as exc:
            self._error(str(exc))
            return
        self.pending.set_visible(True)
        self.spinner.start()
        self._timer = GLib.timeout_add(125, self._run, self._serial, args, method)

    def _error(self, text):
        self.pending.set_visible(False)
        self.spinner.stop()
        self.error.set_label(text)
        self.error.set_visible(True)

    def _run(self, serial, args, method):
        self._timer = None

        def compute():
            if method:
                return (
                    mixing.mix(*args[:6], davies=method == 2),
                    mixing.series(*args[:6], davies=method == 2),
                )
            return thermo.solve(*args)

        try:
            self._task = EXECUTOR.submit(compute)
        except (MemoryError, OSError, RuntimeError):
            self._error(
                local(
                    "Не удалось запустить расчёт. Проверьте доступные ресурсы и повторите попытку.",
                    "Could not start the calculation. Check available resources and try again.",
                )
            )
            return GLib.SOURCE_REMOVE
        self._task.add_done_callback(lambda task: GLib.idle_add(self._complete, serial, args, task))
        return GLib.SOURCE_REMOVE

    def _complete(self, serial, args, task):
        if serial != self._serial:
            return GLib.SOURCE_REMOVE
        self._task = None
        try:
            result, points = task.result()
            self.render(args, result, points)
        except (ArithmeticError, ValueError) as exc:
            self._error(str(exc))
            return GLib.SOURCE_REMOVE
        except (MemoryError, OSError, RuntimeError, GLib.Error):
            self._error(
                local(
                    "Не удалось получить результат. Повторите расчёт.",
                    "Could not display the result. Try recalculating.",
                )
            )
            return GLib.SOURCE_REMOVE
        self.snapshot = args, result, points
        self.pending.set_visible(False)
        self.spinner.stop()
        self.results.set_visible(True)
        self.warning.set_visible(True)
        self.play.set_sensitive(True)
        self.scene.set_opacity(1)
        return GLib.SOURCE_REMOVE

    def render(self, args, result, points):
        a, ca, va, b, cb, vb, temp = args
        self.curve.set_visible(bool(points))
        self.no_curve.set_visible(not points)
        self.value.set_label("pH ≈ " + num(result.ph))
        self.volume.set_label(brief(result.total_ml) + tr(" мл") + "   ·   " + brief(temp) + " °C")
        while child := self.signs.get_first_child():
            self.signs.remove(child)
        expression = _expression(a, b, result)
        self.eq.set_label(expression)
        self.eq_title.set_label(
            local("Уравнение равновесия", "Equilibrium equation")
            if "⇌" in expression
            else local("Формула", "Expression")
        )
        extended = isinstance(result, thermo.Equilibrium)
        neutral = (result.ph + result.poh) / 2 if extended else 7.0
        self.curve.set_series(points, vb, neutral)
        medium = (
            local("Кислая", "Acidic")
            if result.ph < neutral - 0.005
            else local("Щелочная", "Basic")
            if result.ph > neutral + 0.005
            else local("≈ нейтральная", "Near neutral")
        )
        self.signs.append(line(local("Среда", "Solution"), medium))
        colors = ["e0effa"] * 3
        solid = None
        gas = False
        if extended:
            feed = [tone(k["totals"], k["species"]) for k in result.feed]
            liquid = tone(result.totals, result.species)
            colors = [c.hex for c in (*feed, liquid)]
            self.signs.append(
                _color_line(
                    local("Цвет раствора", "Liquid color"),
                    local(liquid.ru, liquid.en),
                    None if liquid.uncertain else liquid.hex,
                )
            )
            if result.solids:
                order = sorted(result.solids, key=result.solids.get, reverse=True)
                solid = SOLIDS[order[0]].color or "aeb2c0"
                caption = "  ·  ".join(_phase(x) + "↓" for x in order)
                if len(order) == 1:
                    mass = 1000 * result.solids[order[0]] * molar_mass(_phase(order[0]))
                    caption += "  ·  " + brief(mass, 4) + local(" мг", " mg")
                self.signs.append(
                    _color_line(local("Осадок", "Precipitate"), caption, SOLIDS[order[0]].color)
                )
            if result.gas:
                self.signs.append(line(local("Газ", "Gas"), "CO₂↑  ·  " + _amount(result.gas)))
                gas = True
            if not (result.gas or result.solids):
                if "CO2(g)" in result.candidates and result.species.get("H2CO3", 0) > 1e-6:
                    self.signs.append(
                        line(local("Диоксид углерода", "Carbon dioxide"), local("В растворе", "Dissolved"))
                    )
                else:
                    self.signs.append(
                        line(
                            local("Осадок и газ", "Solids and gas"),
                            local("Не прогнозируются", "None predicted"),
                        )
                    )
            note = local(
                "Цвет и анимация условны. Модель не проверяет безопасность смешивания.",
                "Colors and animation are illustrative. The model cannot assess mixing safety.",
            )
            if temp != 25:
                note += local(
                    " Часть констант не имеет температурной поправки.",
                    " Some constants lack temperature corrections.",
                )
            if result.ionic_strength > 0.1:
                note += local(
                    " Повышенная ионная сила снижает точность.", " High ionic strength reduces accuracy."
                )
            if any(x.uncertain for x in (*feed, liquid)) or any(not SOLIDS[x].color for x in result.solids):
                note += local(" Для части форм цвет неизвестен.", " Some species have unknown colors.")
            for tag, source in zip("AB", result.feed, strict=True):
                if source.get("supersaturated"):
                    names = ", ".join(
                        _phase(k) if k != "CO2(g)" else "CO₂" for k in source["supersaturated"]
                    )
                    note += local(
                        f" Раствор {tag} уже пересыщен по {names}.",
                        f" Solution {tag} is already supersaturated with respect to {names}.",
                    )
            if "I" in result.totals and any(x in result.totals for x in ("Fe(3)", "Cu(2)")):
                note += local(
                    " В этой паре возможны ОВР, которые модель исключает.",
                    " Redox reactions are possible for this pair and are outside the model.",
                )
            if "N(-3)" in result.totals and any(x in result.totals for x in ("Cu(2)", "Ni", "Co(2)")):
                note += local(
                    " Набор амминных комплексов неполон.", " The set of ammine complexes is incomplete."
                )
        else:
            title, _ = mixing.relation(a, b)
            self.signs.append(line(local("Процесс", "Process"), title))
            dose = mixing.equivalence_ml(*args[:5])
            if dose is not None:
                self.signs.append(
                    line(local("Эквивалентность", "Equivalence"), "B ≈ " + brief(dose) + tr(" мл"))
                )
            note = local(
                "Упрощённая модель при 25 °C. Газ, цвет и осадки доступны в PHREEQC.",
                "Simplified model at 25 °C. Use PHREEQC to model gas, color and precipitation.",
            )
            if result.ionic_strength > (0.1 if result.davies else 0.01):
                note += local(
                    " Ионная сила может снижать точность.", " Ionic strength may reduce accuracy."
                )
        if extended and result.warnings:
            note = (
                local(
                    "Предупреждение PHREEQC. Проверьте результат. ",
                    "PHREEQC warning. Verify the result. ",
                )
                + note
            )
            self.warning.remove_css_class("muted")
            self.warning.add_css_class("warning")
        else:
            self.warning.remove_css_class("warning")
            self.warning.add_css_class("muted")
        self.warning.set_label(note)
        self.scene.display(
            _formula(a), _formula(b), *colors, va / (va + vb), solid, gas, animate=self.get_mapped()
        )

    def help(self):
        self.window.info(
            tr("Модель смешивания"),
            local(
                "PHREEQC 3.9 · MINTEQ v4\n\n"
                "Выберите два водных раствора. Диапазон концентраций от 10⁻⁷ до 0,1 моль/л, объёмов от 0,001 до 10 000 мл. "
                "Температура всей смеси фиксирована от 5 до 80 °C. Часть констант задана только при 25 °C. "
                "Объёмы складываются. Для 1 л раствора принято 1 кг воды.\n\n"
                "Модель учитывает ионные активности, доступные комплексы и 46 возможных твёрдых фаз. "
                "При пересыщении допускается выход CO₂ при парциальном давлении 1 атм. Поглощение из воздуха, другие газы, ОВР, теплообмен и скорость реакций исключены.\n\n"
                "В колбах показаны исходные растворы до осаждения. В стакане показан равновесный состав. "
                "Цвет приблизительный, для осадка взят оттенок фазы с наибольшим числом молей. "
                "Серый осадок и нейтральная окраска могут означать отсутствие данных.\n\n"
                "На графике меняется объём B. Для сравнения 11 исходных растворов доступны идеальная модель и модель Дэвиса при 25 °C. "
                "Прогноз не подтверждает совместимость веществ или безопасность опыта.",
                "PHREEQC 3.9 · MINTEQ v4\n\n"
                "Choose two aqueous solutions. Concentrations range from 10⁻⁷ to 0.1 mol/L and volumes from 0.001 to 10,000 mL. "
                "The mixture is held at a fixed temperature from 5 to 80 °C. Some constants are available only at 25 °C. "
                "Volumes are additive. Each liter of solution is assumed to contain 1 kg of water.\n\n"
                "The model includes ion activities, available complexes and 46 possible solid phases. "
                "Supersaturated solutions can release CO₂ at a partial pressure of 1 atm. The model excludes uptake from air, other gases, solute redox reactions, heat exchange and kinetics.\n\n"
                "The flasks show the initial solutions before precipitation. The beaker shows the equilibrium composition. "
                "Colors are approximate. The solid phase with the most moles determines the precipitate color. "
                "Gray solids and neutral liquid colors can indicate missing data.\n\n"
                "The plot varies the volume of B. For comparison, ideal and Davies models are available for 11 stock solutions at 25 °C. "
                "Predictions cannot establish chemical compatibility or safety.",
            ),
        )

    def details(self):
        if not self.snapshot:
            return
        args, r, _ = self.snapshot
        extended = isinstance(r, thermo.Equilibrium)
        dialog = Adw.Dialog(title=tr("Состав смеси"), content_width=535, content_height=680)
        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())
        body = box(True, 11, "dialog-body")
        if extended and r.warnings:
            body.append(label(self.warning.get_label(), "warning", wrap=True))
        for i, symbol in enumerate("AB"):
            k, c, v = args[i * 3 : i * 3 + 3]
            text = f"{symbol}    {_formula(k)}   ·   " + brief(v) + tr(" мл")
            if c:
                text += "   ·   " + brief(c) + tr(" моль/л")
            if extended:
                text += "   ·   pH " + num(r.feed[i]["ph"])
            body.append(label(text, "heading", wrap=True))

        def group(title):
            if title:
                body.append(label(title, "heading", margin_top=8, wrap=True))
            block = box(True, 10, "card", "lab-block")
            body.append(block)
            return block

        block = group("")
        model = "PHREEQC · MINTEQ v4" if extended else tr("Дэвиса" if r.davies else "Идеальная")
        block.append(line("Модель", model))
        block.append(line(local("Температура", "Temperature"), brief(args[6]) + " °C"))
        block.append(line("pH", "≈ " + num(r.ph, 4)))
        if extended:
            block.append(line("pOH", "≈ " + num(r.poh, 4)))
        block.append(line("Общий объём", brief(r.total_ml) + tr(" мл")))
        unit = local(" моль/кг H₂O", " mol/kg H₂O") if extended else tr(" моль/л")
        block.append(line("Ионная сила", brief(r.ionic_strength, 6) + unit))
        dose = mixing.equivalence_ml(*args[:5])
        if dose is not None:
            block.append(
                line(local("Эквивалентный объём B", "Equivalent volume of B"), brief(dose) + tr(" мл"))
            )
        if extended:
            if r.phases:
                phases = group(local("Твёрдые фазы и газ", "Solids and gas"))
                for name, amount in r.phases.items():
                    if name == "CO2(g)":
                        title = local("Газообразный CO₂", "Gaseous CO₂")
                    else:
                        p = SOLIDS[name]
                        title = local(p.ru, p.en) + "  ·  " + _phase(name)
                    phases.append(line(title, _amount(amount)))
                    phases.append(label(phase_equation(name), "heading", wrap=True, selectable=True))
            colors = group(local("Оценка цвета растворов", "Estimated liquid colors"))
            for key, source in zip(("A", "B", "A + B"), [*r.feed, vars(r)], strict=True):
                item = tone(source["totals"], source["species"])
                colors.append(
                    _color_line(key, local(item.ru, item.en), None if item.uncertain else item.hex)
                )
        ions = group(
            local("Растворённые формы", "Dissolved species") if extended else tr("Равновесные концентрации")
        )
        for key, v in sorted(r.species.items(), key=lambda p: -p[1]):
            ions.append(line(_ion(key) if extended else mixing.display_species(key), brief(v, 6) + unit))
        if extended and "H2CO3" in r.species:
            body.append(
                label(
                    local(
                        "CO₂* объединяет растворённый CO₂ и H₂CO₃.",
                        "CO₂* includes dissolved CO₂ and H₂CO₃.",
                    ),
                    "muted",
                    wrap=True,
                )
            )
        residual = (
            local("Остаток баланса зарядов", "Charge balance residual") + " ≈ " + brief(abs(r.residual), 4)
        )
        residual += local(" экв.", " eq") if extended else tr(" моль/л")
        body.append(label(residual, "muted", wrap=True, selectable=True))
        body.append(
            label(
                local(
                    "Число знаков отражает вычислительную точность. Результат зависит от допущений модели.",
                    "Digits reflect numerical precision. Results depend on model assumptions.",
                ),
                "muted",
                wrap=True,
            )
        )
        toolbar.set_content(scroll(body))
        dialog.set_child(toolbar)
        dialog.present(self.window)

    def export(self):
        if not self.snapshot or not self.save.get_sensitive():
            return
        args, r, points = self.snapshot
        report = (
            thermo.report(args, r, points)
            if isinstance(r, thermo.Equilibrium)
            else mixing.report(args[:6], r, points)
        )
        data = report.encode("utf-8-sig")
        save = Gtk.FileDialog(title=tr("Экспорт расчёта"), initial_name="mixture.csv")

        def chosen(chooser, result):
            try:
                target = chooser.save_finish(result)
            except GLib.Error as exc:
                if not exc.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                    self.window.toast(tr("Не удалось сохранить файл CSV"))
                return
            self._write_csv(target, data)

        save.save(self.window, None, chosen)

    def _write_csv(self, target, data):
        app = self.window.get_application()
        if app is None:
            return

        def finish(message):
            try:
                self.save.set_sensitive(True)
                if self.window.get_visible():
                    self.window.toast(tr(message))
            finally:
                app.release()

        def written(file, result):
            try:
                file.replace_contents_finish(result)
            except GLib.Error:
                finish("Не удалось записать файл CSV")
            else:
                finish("Расчёт сохранён")

        # Keep the application alive if the last window closes during the write.
        self.save.set_sensitive(False)
        app.hold()
        try:
            target.replace_contents_bytes_async(
                GLib.Bytes.new(data),
                None,
                False,
                Gio.FileCreateFlags.PRIVATE | Gio.FileCreateFlags.REPLACE_DESTINATION,
                None,
                written,
            )
        except (GLib.Error, MemoryError, OSError):
            finish("Не удалось записать файл CSV")
