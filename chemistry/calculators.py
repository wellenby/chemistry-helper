"""Localized calculations and shared fields for the solution tools."""

from __future__ import annotations

from gi.repository import Gtk

from .i18n import en, local, tr
from .mixing import parse_number
from .preparation import assay, dilution_ml, molar_mass, weighed_mass
from .widgets import box, button, hero, label, styled, weak_callback

CALC_INFO = (
    "Для расчёта навески укажите формулу вещества с учётом кристаллизационной воды, "
    "конечную молярность и объём готового раствора. Чистота — массовая доля "
    "указанного вещества в процентах.\n\nПри разбавлении объём в результате "
    "относится к исходному раствору. Конечный объём задаётся независимо.\n\n"
    "В титровании задайте стехиометрические коэффициенты из уравнения реакции. "
    "Не подменяйте объём в точке эквивалентности объёмом при pH 7."
)


def brief(value, digits=7):
    number = format(value, f".{digits}g")
    return number if en() else number.replace(".", ",")


def field(name, initial, *, text=False):
    name = tr(name)
    if not text:
        initial = initial.replace(",", ".") if en() else initial.replace(".", ",")
    wrap = box(True, 5, hexpand=True)
    wrap.append(label(name, "entry-caption", wrap=True, vexpand=True, yalign=1))
    # Keep one extra character so an overlong paste fails validation instead of
    # silently turning a truncated formula or exponent into a different result.
    entry = styled(
        Gtk.Entry(text=initial, width_chars=6, max_length=129 if text else 33, hexpand=True), "entry-number"
    )
    entry.update_property([Gtk.AccessibleProperty.LABEL], [name])
    entry.set_input_purpose(Gtk.InputPurpose.FREE_FORM if text else Gtk.InputPurpose.NUMBER)
    wrap.append(entry)
    return wrap, entry


def line(key, value):
    group = box(False, 10)
    group.append(label(tr(key), "muted", hexpand=True, wrap=True))
    group.append(
        label(value, "heading", selectable=True, xalign=1, wrap=True, justify=Gtk.Justification.RIGHT)
    )
    return group


class Calculations(Gtk.Box):
    PANELS = (
        (
            "Навеска",
            [
                ("Формула", "NaCl"),
                ("Концентрация, моль/л", "0,1"),
                ("Конечный объём, мл", "250"),
                ("Чистота, %", "100"),
            ],
        ),
        (
            "Разбавление",
            [
                ("Исходная концентрация, моль/л", "0,1"),
                ("Конечная концентрация, моль/л", "0,01"),
                ("Конечный объём, мл", "100"),
            ],
        ),
        (
            "Титрование",
            [
                ("Титрант, моль/л", "0,01"),
                ("Титрант в точке эквивалентности, мл", "25"),
                ("Объём пробы, мл", "20"),
                ("Коэффициент пробы, ν₁", "1"),
                ("Коэффициент титранта, ν₂", "1"),
            ],
        ),
    )

    def __init__(self, window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        self.window = window
        self.append(hero("calc"))
        self.selector = Gtk.DropDown.new_from_strings([tr(title) for title, _ in self.PANELS])
        self.selector.update_property([Gtk.AccessibleProperty.LABEL], [tr("Тип расчёта")])
        top = box(False, 6)
        top.append(label(local("Задача", "Task"), "heading", "block-title", hexpand=True))
        top.append(self.selector)
        top.append(
            button(
                "dialog-information-symbolic",
                tr("О расчётах"),
                lambda: window.info(tr("Расчёты"), tr(CALC_INFO)),
            )
        )
        self.append(top)
        self.columns = box(False, 20, homogeneous=True, vexpand=False, valign=Gtk.Align.START)
        self.append(self.columns)
        self.stack = Gtk.Stack(vhomogeneous=False, hhomogeneous=False)
        self.entries = []
        self.columns.append(self.stack)
        for i, (_, fields) in enumerate(self.PANELS):
            group = box(True, 14, "card", "lab-block")
            entries = []
            for name, initial in fields:
                row, entry = field(name, initial, text=(name == "Формула"))
                row.set_vexpand(False)
                entry.connect("changed", weak_callback(self.refresh))
                group.append(row)
                entries.append(entry)
            self.entries.append(entries)
            self.stack.add_named(group, str(i))
        output = box(True, 11, "card", "lab-block")
        self.caption = label("", "heading", "block-title", wrap=True)
        self.answer = label("", "lab-number", selectable=True, wrap=True)
        self.formula = label("", "equation", wrap=True, selectable=True)
        self.note = label("", "body-note", wrap=True, vexpand=True, yalign=0)
        for control in (
            self.caption,
            self.answer,
            self.formula,
            styled(Gtk.Separator(), "lab-rule"),
            self.note,
        ):
            output.append(control)
        self.copy = styled(Gtk.Button(label=tr("Копировать результат")), "suggested-action", "primary")
        self.copy.connect("clicked", weak_callback(self.copy_result))
        output.append(self.copy)
        self.columns.append(output)
        self.selector.connect("notify::selected", weak_callback(self.refresh))
        self.refresh()

    def copy_result(self, *_):
        self.get_clipboard().set(self.answer.get_label())
        self.window.toast(tr("Результат скопирован"))

    def refresh(self, *_):
        i = self.selector.get_selected()
        self.stack.set_visible_child_name(str(i))
        raw = [e.get_text() for e in self.entries[i]]
        self.copy.set_sensitive(False)
        eq = ""
        try:
            if i == 0:
                # A full entry may contain a truncated paste. Check before trimming.
                f = raw[0].strip() if len(raw[0]) <= 128 else raw[0]
                molar = molar_mass(f)
                eq = tr("M = {0} г/моль", brief(molar, 8))
                value = weighed_mass(f, *(parse_number(s) for s in raw[1:]))
                title, result = tr("Теоретическая навеска"), brief(value, 9) + tr(" г")
                eq = tr("m = cVM / w\nM = {0} г/моль", brief(molar, 8))
                text = tr(
                    "V — конечный объём в литрах, w — массовая доля от 0 до 1. "
                    "Используйте фактическую формулу, включая воду кристаллизации. "
                    "Расчёт не проверяет существование вещества и его растворимость."
                )
            elif i == 1:
                value = dilution_ml(*(parse_number(s) for s in raw))
                title, result = tr("Объём исходного раствора"), brief(value, 9) + tr(" мл")
                eq = "V₁ = c₂V₂ / c₁"
                text = tr(
                    "V₂ обозначает объём готового раствора. Формула предполагает сохранение "
                    "количества растворённого вещества при разбавлении."
                )
            else:
                value = assay(*(parse_number(s) for s in raw))
                title, result = tr("Концентрация в пробе"), brief(value, 9) + tr(" моль/л")
                eq = "c₁ = c₂V₂ν₁ / (V₁ν₂)"
                text = tr(
                    "Индекс 1 относится к пробе, индекс 2 — к титранту. "
                    "Расчёт предполагает одну количественную реакцию с известной "
                    "стехиометрией и установленную точку эквивалентности."
                )
        except (ValueError, ArithmeticError) as exc:
            title, result, text = tr("Проверьте ввод"), "—", str(exc)
            self.note.add_css_class("error")
        else:
            self.copy.set_sensitive(True)
            self.note.remove_css_class("error")
        self.caption.set_label(title)
        self.answer.set_label(result)
        self.formula.set_label(eq)
        self.formula.set_visible(bool(eq))
        self.note.set_label(text)
