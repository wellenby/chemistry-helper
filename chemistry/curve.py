"""Interactive pH plot for the addition of solution B."""

from __future__ import annotations

import itertools
import math
from bisect import bisect_left

import cairo
from gi.repository import Adw, Gdk, Gtk, Pango, PangoCairo

from .art import rgb, watch_style
from .i18n import en, tr
from .model import num
from .widgets import weak_callback


def _volume(value: float) -> str:
    text = format(value, ".7g")
    return text if en() else text.replace(".", ",")


def _ticks(stop, slots):
    """Use round intervals and reserve space for an arbitrary right endpoint."""
    raw = stop / max(1, slots)
    unit = 10 ** math.floor(math.log10(raw))
    step = next(n * unit for n in (1, 2, 2.5, 5, 10) if n * unit >= raw)
    return [i * step for i in range(math.ceil(stop / step)) if i * step <= stop - 0.85 * raw] + [stop]


class Curve(Gtk.DrawingArea):
    """Inspect actual samples without interpolating across steep pH changes."""

    def __init__(self):
        super().__init__(hexpand=True, content_height=220, accessible_role=Gtk.AccessibleRole.IMG)
        self._points = ()
        self._current = 0
        self._hover = None
        self._plot = None
        self._style = Adw.StyleManager.get_default()
        watch_style(self, Curve._style_changed, "dark", "high-contrast")
        self.set_draw_func(weak_callback(self._draw))
        motion = Gtk.EventControllerMotion()
        motion.connect("motion", weak_callback(self._motion))
        motion.connect("leave", lambda ctl: ctl.get_widget()._inspect(None))
        self.add_controller(motion)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", weak_callback(self._key))
        self.add_controller(keys)
        self.connect("notify::has-focus", Curve._focus_changed)
        self._describe()

    def set_series(self, points: list[tuple[float, float]], current_ml: float, neutral: float = 7.0):
        """Replace the series atomically. An empty list clears the plot."""
        series = tuple(points)
        if series:
            if (
                len(series) < 2
                or series[0][0] != 0
                or any(not 0 <= v <= 10000 or not 0 <= ph <= 14 for v, ph in series)
                or any(a[0] >= b[0] for a, b in itertools.pairwise(series))
            ):
                raise ValueError(tr("Некорректные данные для графика pH"))
            current = bisect_left(series, (current_ml,))
            if current == len(series) or series[current][0] != current_ml:
                raise ValueError(tr("Текущий объём отсутствует на графике"))
            self._current = current
        self._neutral = neutral
        self._points = series
        self._hover = self._plot = None
        self.set_focusable(bool(series))
        self.set_cursor_from_name("crosshair" if series else "default")
        self._describe()
        self.queue_draw()

    def _style_changed(self, *_):
        self.queue_draw()

    def _label(self, index):
        volume, value = self._points[index]
        return tr("{0} мл  ·  pH {1}", _volume(volume), num(value))

    def _describe(self):
        title = tr("Зависимость pH от объёма раствора B")
        if self._points:
            title += ". " + self._label(self._current if self._hover is None else self._hover)
        self.update_property([Gtk.AccessibleProperty.LABEL], [title])

    def _inspect(self, index):
        if index != self._hover:
            self._hover = index
            self._describe()
            self.queue_draw()

    def _motion(self, _controller, x, y):
        if not self._plot:
            return
        left, top, right, bottom = self._plot
        if not (left - 6 <= x <= right + 6 and top - 6 <= y <= bottom + 6):
            self._inspect(None)
            return
        target = self._points[-1][0] * (x - left) / (right - left)
        i = min(len(self._points) - 1, bisect_left(self._points, (target,)))
        if i and target - self._points[i - 1][0] < self._points[i][0] - target:
            i -= 1
        # A steep transition can put many samples into one screen pixel.
        # Near the line, resolve those samples using pointer height as well.
        dx = 5 * self._points[-1][0] / (right - left)
        start = bisect_left(self._points, (target - dx,))
        end = bisect_left(self._points, (target + dx,))
        distance = 10
        for j in range(start, end):
            v, value = self._points[j]
            d = math.hypot((v - target) * 5 / dx, bottom - value * (bottom - top) / 14 - y)
            if d < distance:
                i, distance = j, d
        self._inspect(i)

    def _focus_changed(self, *_):
        if not self.has_focus():
            self._inspect(None)
        self.queue_draw()

    def _key(self, _controller, key, _code, state):
        if not self._points or state & (Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.CONTROL_MASK):
            return False
        i = self._current if self._hover is None else self._hover
        last = len(self._points) - 1
        positions = {
            Gdk.KEY_Left: max(i - 1, 0),
            Gdk.KEY_Right: min(i + 1, last),
            Gdk.KEY_Home: 0,
            Gdk.KEY_End: last,
            Gdk.KEY_Escape: None,
        }
        if key not in positions:
            return False
        self._inspect(positions[key])
        return True

    def _draw(self, _widget, cr, width, height):
        self._plot = None
        if not self._points:
            return
        dark = self._style.get_dark()
        contrast = self._style.get_high_contrast()
        ink = rgb("f3efff" if dark else "292738")
        accent = ink if contrast else rgb("baa3ff" if dark else "6841cf")
        layout = self.create_pango_layout("")
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_scale_new(0.9))
        attrs.insert(Pango.attr_font_features_new("tnum 1"))
        layout.set_attributes(attrs)

        def measure(text):
            layout.set_text(text, -1)
            return layout.get_pixel_size()

        def label(text, x, y, align=0.5, color=ink, alpha=0.75):
            w, h = measure(text)
            cr.set_source_rgba(*color, 1 if contrast else alpha)
            cr.move_to(round(x - w * align), round(y - h / 2))
            PangoCairo.show_layout(cr, layout)

        xmax = self._points[-1][0]
        last_width, line = measure(_volume(xmax))
        mid = num(self._neutral, 2).rstrip("0").rstrip(".,")
        left = max(measure("14")[0], measure("pH")[0], measure(mid)[0]) + 11
        top = line * 1.5 + 5
        right = width - max(11, last_width / 2 + 2)
        bottom = height - 2 * line - 14
        if right - left < 60 or bottom - top < 40:
            return
        self._plot = left, top, right, bottom

        def px(volume):
            return left + (right - left) * (volume / xmax)

        def py(value):
            return bottom - (bottom - top) * (value / 14)

        def rule(x, y, x2, y2, alpha, color=ink, dash=()):
            cr.set_source_rgba(*color, min(1, alpha * (2 if contrast else 1)))
            cr.set_line_width(1)
            cr.set_dash(dash)
            cr.move_to(round(x) + 0.5, round(y) + 0.5)
            cr.line_to(round(x2) + 0.5, round(y2) + 0.5)
            cr.stroke()
            cr.set_dash(())

        def dot(x, y, radius, color, alpha=1):
            cr.set_source_rgba(*color, alpha)
            cr.arc(x, y, radius, 0, math.tau)
            cr.fill()

        cr.save()
        reading = self._label(self._current)
        reading_width = measure(reading)[0]
        if width >= reading_width + left + 24:
            label(reading, width - 2, line / 2, 1, accent, 1)
            dot(width - reading_width - 13, line / 2, 4, accent)
        # The neutral reference uses a different line style as well as a tint.
        label("pH", left - 8, line / 2, 1, alpha=0.95)
        levels = (0, 4, self._neutral, 10, 14) if bottom - top > 6.6 * line else (0, self._neutral, 14)
        for level in levels:
            y = py(level)
            if level == self._neutral:
                rule(left, y, right, y, 0.46, accent, (4, 4))
                label(mid, left - 9, y, 1, accent, 1)
            else:
                rule(left, y, right, y, 0.22 if not level else 0.11)
                label(str(level), left - 9, y, 1)
        slots = min(10, int((right - left) / max(last_width + 20, 3.8 * line)))
        for tick in _ticks(xmax, slots):
            x = px(tick)
            rule(x, top, x, bottom, 0.22 if not tick else 0.075)
            label(_volume(tick), x, bottom + 6 + line / 2)
        title = tr("Объём раствора B, мл")
        if measure(title)[0] > width:
            title = tr("Объём B, мл")
        label(title, (left + right) / 2, height - line / 2, alpha=0.88)

        cr.move_to(left, py(self._points[0][1]))
        for volume, value in self._points[1:]:
            cr.line_to(px(volume), py(value))
        cr.set_source_rgb(*accent)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_width(3 if contrast else 2.6)
        cr.stroke_preserve()
        cr.line_to(right, bottom)
        cr.line_to(left, bottom)
        cr.close_path()
        fade = cairo.LinearGradient(0, top, 0, bottom)
        fade.add_color_stop_rgba(0, *accent, 0.2)
        fade.add_color_stop_rgba(1, *accent, 0.015)
        cr.set_source(fade)
        cr.fill()

        volume, value = self._points[self._current]
        x, y = px(volume), py(value)
        rule(x, y, x, bottom, 0.55, accent, (3, 5))
        dot(x, y, 10, accent, 0.18)
        dot(x, y, 6.7, rgb("302f38" if dark else "ffffff"))
        dot(x, y, 4.8, accent)
        index = self._hover
        if index is None and self.has_visible_focus():
            index = self._current
        if index is not None:
            volume, value = self._points[index]
            x, y = px(volume), py(value)
            if index != self._current:
                rule(x, top, x, bottom, 0.38, ink, (2, 4))
                dot(x, y, 5, accent)
                dot(x, y, 2.8, rgb("302f38" if dark else "ffffff"))
            text = self._label(index)
            w, h = measure(text)
            if w + h + 14 > width:
                text = text.replace("  ·  ", "\n")
                layout.set_alignment(Pango.Alignment.CENTER)
                w, h = measure(text)
            radius = h / 2 + 6
            center = max(w / 2 + radius + 1, min(x, width - w / 2 - radius - 1))
            cy = y - radius - 14 if y > (top + bottom) / 2 else y + radius + 14
            cy = min(height - radius - 1, max(radius + 1, cy))
            cr.set_source_rgb(*ink)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.set_line_width(2 * radius)
            cr.move_to(center - w / 2, cy)
            cr.line_to(center + w / 2, cy)
            cr.stroke()
            label(text, center, cy, 0.5, rgb("292738" if dark else "ffffff"), 1)
        cr.restore()
