"""Vector glassware, liquid levels and reaction effects for the mixing page."""

from __future__ import annotations

import math
import random
from string import hexdigits

import cairo
from gi.repository import Adw, Gtk, Pango, PangoCairo

from .art import rgb, watch_style
from .i18n import en
from .widgets import weak_callback

_CLEAR = "e0effa"
_WHITE = rgb("ffffff")
_PI = math.pi
_BASE = 155
_FLASK = (
    (-14, 0),
    (14, 0),
    (14, 34),
    (47, 97),
    (48, 104),
    (45, 111),
    (39, 114),
    (-39, 114),
    (-45, 111),
    (-48, 104),
    (-47, 97),
    (-14, 34),
)


def _clamp(t):
    return min(1.0, max(0.0, t))


def _smooth(t):
    t = _clamp(t)
    return t * t * (3 - 2 * t)


def _blend(a, b, weight):
    if weight == 1:
        return b
    return tuple(x + (y - x) * weight for x, y in zip(a, b, strict=True))


def _gradient(x, y, x2, y2, *stops):
    pattern = cairo.LinearGradient(x, y, x2, y2)
    for position, color, alpha in stops:
        pattern.add_color_stop_rgba(position, *color, alpha)
    return pattern


def _oval(cr, x, y, rx, ry, color, alpha=1.0, line=0):
    if rx <= 0 or ry <= 0:
        return
    cr.save()
    cr.translate(x, y)
    cr.scale(rx, ry)
    cr.new_sub_path()
    cr.arc(0, 0, 1, 0, math.tau)
    cr.restore()
    cr.set_source_rgba(*color, alpha)
    if line:
        cr.set_line_width(line)
        cr.stroke()
    else:
        cr.fill()


def _stroke(cr, x, y, xx, yy, color, alpha, weight=1):
    cr.move_to(x, y)
    cr.line_to(xx, yy)
    cr.set_source_rgba(*color, alpha)
    cr.set_line_width(weight)
    cr.stroke()


def _polygon(angle):
    c, s = math.cos(angle), math.sin(angle)
    return [(x * c - y * s, x * s + y * c) for x, y in _FLASK]


def _section(points, level):
    """Clip the rotated vessel by a horizontal plane in world coordinates."""
    poly, cuts = [], []
    x, y = points[-1]
    for u, v in points:
        if (v >= level) != (y >= level):
            xx = x + (u - x) * (level - y) / (v - y)
            cuts.append(xx)
            poly.append((xx, level))
        if v >= level:
            poly.append((u, v))
        x, y = u, v
    area = abs(sum(x * v - y * u for (x, y), (u, v) in zip(poly, poly[1:] + poly[:1], strict=True))) / 2
    return area, cuts


def _capacity(angle):
    return _section(_polygon(angle), 14 * math.sin(angle))[0]


def _tilt(area):
    """Find the angle at which the surface just reaches the pouring lip."""
    low, high = 1.0, 1.48
    for _ in range(14):
        mid = (low + high) / 2
        if _capacity(mid) > area:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def _surface(angle, area):
    points = _polygon(angle)
    low, high = min(y for _, y in points), max(y for _, y in points)
    for _ in range(14):
        level = (low + high) / 2
        if _section(points, level)[0] > area:
            low = level
        else:
            high = level
    level = (low + high) / 2
    _, cuts = _section(points, level)
    return level, min(cuts), max(cuts)


def _liquid(cr, color, left, right, level, floor, dark, depth):
    """Tint the transmission, meniscus and reflected edges separately."""
    clear = color == rgb(_CLEAR)
    light = _blend(color, _WHITE, 0.52)
    shade = _blend(color, rgb("488fcc" if clear else "272f79"), 0.56 if clear else 0.29)
    cr.set_source(
        _gradient(
            0,
            level,
            0,
            floor,
            (0, light if not dark else color, 0.86),
            (0.26, color, 0.8 if not dark else 0.64),
            (1, shade, 0.89),
        )
    )
    cr.rectangle(-190, level, 380, 220)
    cr.fill()
    cx, rx = (left + right) / 2, (right - left) / 2
    _oval(cr, cx, level, rx, depth, shade, 0.88)
    _oval(cr, cx, level - 0.5, rx, depth, light if not dark else color, 0.84)
    _oval(cr, cx, level, rx, depth, _WHITE, 0.9, 1.25)
    _oval(cr, cx - rx * 0.37, level - depth * 0.25, rx * 0.31, depth * 0.22, _WHITE, 0.55)


class _Painter:
    def __init__(self, cr, dark):
        self.cr = cr
        self.dark = dark
        self.line = rgb("a0caff" if dark else "536cac")
        self.violet = rgb("c0afff" if dark else "7656cb")
        self.ink = rgb("f6f2ff" if dark else "302452")

    def backdrop(self, w, h):
        cr = self.cr
        colors = ("213951", "322c53", "473052") if self.dark else ("dff2fc", "e6e2ff", "f7e3fa")
        cr.set_source(_gradient(0, 20, w, 130, *[(j / 2, rgb(c), 1.0) for j, c in enumerate(colors)]))
        cr.paint()
        glow = cairo.RadialGradient(w / 2, 95, 10, w / 2, 95, 170)
        glow.add_color_stop_rgba(0, *rgb("b198ff" if self.dark else "ffffff"), 0.22 if self.dark else 0.82)
        glow.add_color_stop_rgba(1, *_WHITE, 0)
        cr.set_source(glow)
        cr.paint()
        y_start = 12 - 17 * math.ceil((h - 212) / 34)
        for i in range(10, int(w), 17):
            for j in range(y_start, 136, 17):
                _oval(cr, i, j, 0.9, 0.9, self.violet, 0.17)
        if w > 645:
            for origin, sign, y in [(0, 1, 29), (w, -1, 134)]:
                centers = [
                    (origin + sign * i, y + sign * j)
                    for i, j in ((-9, 32), (21, 14), (51, 31), (51, 66), (21, 84), (-9, 67))
                ]
                for (x, a), (u, b) in zip(centers, centers[1:] + centers[:1], strict=True):
                    _stroke(cr, x, a, u, b, self.violet, 0.15, 2)
                    _oval(cr, x, a, 4, 4, self.violet, 0.24)
        cr.set_source(
            _gradient(
                0,
                136,
                0,
                212,
                (0, self.violet, 0.17),
                (0.42, self.violet, 0.09),
                (1, _WHITE, 0.04 if self.dark else 0.24),
            )
        )
        cr.rectangle(0, 136, w, h)
        cr.fill()
        _stroke(cr, 0, 136, w, 136, _WHITE, 0.33, 1.2)

    def shadow(self, x, r, alpha=1.0):
        for n in range(8):
            _oval(
                self.cr,
                x + 3,
                _BASE + 3,
                r * (0.77 + 0.065 * n),
                4 + n * 1.2,
                rgb("0d062e" if self.dark else "524484"),
                0.049 * alpha,
            )

    def glass(self, path, r):
        cr = self.cr
        path()
        cr.set_source(
            _gradient(
                -r,
                0,
                r,
                0,
                (0, self.line, 0.24),
                (0.14, _WHITE, 0.59),
                (0.36, _WHITE, 0.14),
                (0.73, _WHITE, 0.2),
                (0.95, self.line, 0.23),
                (1, _WHITE, 0.66),
            )
        )
        cr.fill_preserve()
        cr.set_source_rgba(*self.line, 0.9)
        cr.set_line_width(1.7)
        cr.stroke()

    def rim(self, x, y, r, depth):
        cr = self.cr
        _oval(cr, x, y, r, depth, self.line, 0.36)
        _oval(cr, x, y, r, depth, self.line, 0.94, 1.7)
        _oval(cr, x, y - 0.2, r - 1.3, depth - 1, _WHITE, 0.95, 1.8)
        _oval(cr, x, y + 1, r - 3.5, max(depth - 2.8, 0.7), self.line, 0.7, 1)
        _oval(cr, x - r * 0.46, y + depth * 0.78, r * 0.24, 1.1, _WHITE, 0.98)

    def flask(self, x, y, angle, sign, color, area):
        cr = self.cr
        cr.save()
        cr.translate(x, y)
        cr.scale(sign, 1)
        cr.rotate(angle)

        def path():
            cr.move_to(-15, 0)
            cr.line_to(-15, 29)
            cr.curve_to(-15, 34, -16, 36, -18, 40)
            cr.line_to(-48, 96)
            cr.curve_to(-54, 108, -47, 116, -38, 116)
            cr.curve_to(-23, 119, 23, 119, 38, 116)
            cr.curve_to(47, 116, 54, 108, 48, 96)
            cr.line_to(18, 40)
            cr.curve_to(16, 36, 15, 34, 15, 29)
            cr.line_to(15, 0)
            cr.close_path()

        self.glass(path, 50)
        cr.save()
        path()
        cr.clip()
        cr.rotate(-angle)
        level, left, right = _surface(angle, area)
        _liquid(
            cr,
            color,
            left,
            right,
            level,
            116 * math.cos(angle) + 42 * math.sin(angle),
            self.dark,
            1.4 + (right - left) * 0.052,
        )
        cr.restore()
        _oval(cr, 0, 111, 42, 4.7, self.line, 0.18)
        _stroke(cr, -9, 5, -9, 29, _WHITE, 0.85, 4.3)
        _stroke(cr, 10, 4, 10, 31, self.line, 0.42, 2.8)
        _stroke(cr, -17, 47, -38, 89, _WHITE, 0.68, 6)
        _stroke(cr, -22, 46, -44, 90, _WHITE, 0.85, 1.3)
        _stroke(cr, 20, 51, 42, 94, self.line, 0.26, 4)
        _stroke(cr, -40, 96, -42, 101, _WHITE, 0.9, 4.5)
        for i in range(8):
            dx = 2 if i % 2 == 0 else 8
            _stroke(cr, dx, 48 + i * 7.3, 13 + i * 2.5, 48 + i * 7.3, self.line, 0.68, 1.5)
            _stroke(cr, dx, 47.4 + i * 7.3, 13 + i * 2.5, 47.4 + i * 7.3, _WHITE, 0.8, 1)
        cr.move_to(-44, 109)
        cr.curve_to(-41, 118, 36, 118, 43, 110)
        cr.set_source_rgba(*_WHITE, 0.82)
        cr.set_line_width(2)
        cr.stroke()
        self.rim(0, 0, 18.5, 4.5)
        cr.restore()

    def beaker(self, x, level, color, sediment, gas, progress, reaction, pulse):
        cr = self.cr
        cr.save()
        cr.translate(x, 0)

        def path():
            cr.move_to(-63, 54)
            cr.line_to(-60, 143)
            cr.curve_to(-60, 153, -56, 156, -45, 158)
            cr.curve_to(-20, 161, 20, 161, 45, 158)
            cr.curve_to(56, 156, 60, 153, 60, 143)
            cr.line_to(63, 54)
            cr.curve_to(48, 62, -48, 62, -63, 54)
            cr.close_path()

        self.glass(path, 63)
        self.rim(0, 54, 65.5, 9.5)
        if level < 155:
            cr.save()
            path()
            cr.clip()
            _liquid(cr, color, -62, 62, level, 158, self.dark, min(8.7, 155 - level))
            for sign in (-1, 1):
                for i in range(2):
                    t = (progress * 11 + i / 2) % 1
                    _oval(cr, sign * 17, level, 5 + t * 20, 1.5 + t * 3, _WHITE, (1 - t) * pulse, 1.4)
            if sediment and reaction:
                self.solid(sediment, level, reaction, progress)
            if gas and reaction:
                self.bubbles(level, progress, reaction)
            cr.restore()
        for i in range(11):
            y = 73 + i * 6.5
            _stroke(cr, 27 if i % 2 == 0 else 37, y, 48, y - 1.4, self.line, 0.84, 1.4)
            _stroke(cr, 27 if i % 2 == 0 else 37, y - 0.9, 48, y - 2.3, _WHITE, 0.92, 1.1)
        for offset, alpha, width in ((-55, 0.82, 2), (-49, 0.64, 6), (-39, 0.3, 2), (54, 0.62, 3)):
            _stroke(cr, offset, 64, offset * 0.96, 142, _WHITE, alpha, width)
        cr.move_to(-55, 148)
        cr.curve_to(-50, 159, 49, 159, 55, 148)
        cr.set_source_rgba(*_WHITE, 0.95)
        cr.set_line_width(2.5)
        cr.stroke()
        cr.restore()

    def solid(self, color, level, reaction, progress):
        rng = random.Random(253)
        cr = self.cr
        shadow = _blend(color, rgb("51416a"), 0.34)
        bottom = 155 - 10 * _smooth((progress - 0.54) / 0.42)
        if bottom < 154:
            cr.move_to(-59, bottom)
            cr.curve_to(-14, bottom - 5, 20, bottom + 7, 59, bottom - 1)
            cr.line_to(59, 160)
            cr.line_to(-59, 160)
            cr.close_path()
            cr.set_source(_gradient(0, bottom, 0, 159, (0, color, 1), (1, shadow, 0.95)))
            cr.fill()
        for i in range(140):
            x = rng.uniform(-57, 57)
            birth = rng.uniform(0, 0.47)
            fall = _smooth((reaction - birth) / rng.uniform(0.26, 0.53))
            y0 = level + (152 - level) * rng.uniform(0.12, 0.74)
            y = y0 + (rng.uniform(143, 156) - y0) * fall
            x += 8 * math.sin(i + 16 * progress) * (1 - fall)
            radius = rng.uniform(1, 3.6)
            tint = _blend(color, shadow if i % 4 == 0 else _WHITE, rng.uniform(0.1, 0.6))
            _oval(cr, x, y, radius, radius * 0.7, tint, _smooth((reaction - birth) * 8))

    def bubbles(self, level, progress, reaction):
        rng = random.Random(178)
        for i in range(32):
            x, speed = rng.uniform(-43, 43), rng.uniform(1.6, 3.2)
            offset = (rng.random() + progress * speed) % 1
            r = rng.uniform(1.3, 4.7) * (1 - 0.35 * offset)
            y = 148 + (level - 16 - 148) * offset
            x += 4 * math.sin(i + 21 * progress)
            alpha = _smooth(reaction * 5) * _smooth((1 - offset) * 8)
            _oval(self.cr, x, y, r, r, _WHITE, alpha * 0.25)
            _oval(self.cr, x, y, r, r, self.line, alpha * 0.75, 0.9)
            _oval(self.cr, x - 0.24 * r, y - 0.26 * r, 0.52 * r, 0.48 * r, _WHITE, alpha * 0.97)

    def jet(self, x, y, sign, color, level, flow, progress):
        if flow <= 0:
            return
        cr = self.cr
        start = _clamp((progress - 1) * 11)
        end = _clamp(progress * 11)
        for dx, width, tint, alpha in (
            (0, 3.2, self.line, 0.79),
            (0, 1.0, color, 0.98),
            (-1.6, -2.4, _WHITE, 0.74),
        ):
            cr.set_source_rgba(*tint, alpha * min(1, flow * 2))
            cr.set_line_width(max(1.0, 5.2 * flow + width))
            for i in range(26):
                t = start + (end - start) * i / 25
                cr.line_to(
                    x + sign * (17 * t + dx) + math.sin(10 * t + 80 * progress) * 0.28,
                    y + (level - y) * t * t,
                )
            cr.stroke()


class Scene(Gtk.DrawingArea):
    """Two source flasks and a receiving beaker. No permanent animation loop."""

    def __init__(self):
        super().__init__(
            content_height=212,
            hexpand=True,
            accessible_role=Gtk.AccessibleRole.IMG,
            overflow=Gtk.Overflow.HIDDEN,
            can_target=False,
        )
        self.add_css_class("hero")
        self._callback = None
        self._style = Adw.StyleManager.get_default()
        watch_style(self, Scene._style_changed, "dark")
        self.connect("unmap", Scene._stop)
        self.set_draw_func(weak_callback(self._draw))
        self.display("", "", _CLEAR, _CLEAR, _CLEAR, 0.5)

    def _style_changed(self, *_):
        self.queue_draw()

    def display(
        self,
        formula_a: str,
        formula_b: str,
        color_a: str,
        color_b: str,
        color_mix: str,
        fraction_a: float,
        solid: str | None = None,
        gas: bool = False,
        animate: bool = False,
    ):
        colors = [color_a, color_b, color_mix] + ([solid] if solid is not None else [])
        if not 0 <= fraction_a <= 1:
            raise ValueError("Invalid volume fraction" if en() else "Некорректная объёмная доля")
        if any(len(c) != 6 or not all(ch in hexdigits for ch in c) for c in colors):
            raise ValueError("Invalid color" if en() else "Некорректный цвет")
        palette = [rgb(c) for c in colors]
        self._formulas = formula_a, formula_b
        self._colors = palette[:3]
        self._solid = palette[3] if solid else None
        self._gas = gas
        self._fraction = fraction_a
        caption = f"A {formula_a}, B {formula_b}."
        if solid:
            caption += " A precipitate forms." if en() else " Выпадает осадок."
        if gas:
            caption += " Gas is released." if en() else " Выделяется газ."
        self.update_property([Gtk.AccessibleProperty.LABEL], [caption])
        if animate:
            self.replay()
        else:
            self._stop()

    def _stop(self, *_):
        if self._callback is not None:
            self.remove_tick_callback(self._callback)
            self._callback = None
        self._progress = 1.0
        self.queue_draw()

    def replay(self, *, manual=False):
        self._stop()
        if manual or self.get_settings().get_property("gtk-enable-animations"):
            self._progress = 0.0
            self._started = None
            self._callback = self.add_tick_callback(self._tick)

    def _tick(self, _widget, clock):
        now = clock.get_frame_time()
        if self._started is None:
            self._started = now
        self._progress = _clamp((now - self._started) / 3_600_000)
        self.queue_draw()
        if self._progress >= 1:
            self._callback = None
            return False
        return True

    def _caption(self, cr, painter, x, text, n, room, stacked=False):
        dark = painter.dark
        bg = ("124e4c", "612940", "513988") if dark else ("c7f5ea", "ffdaeb", "d9cfff")
        fg = ("8af4d6", "ffb6d2", "eadfff") if dark else ("07695e", "af205e", "5634ac")
        layout = self.create_pango_layout("")
        desc = layout.get_font_description() or self.get_pango_context().get_font_description().copy()
        desc.set_weight(Pango.Weight.BOLD)
        tag = ("A", "B", "A+B")[n]

        def size(value, font):
            desc.set_absolute_size(font * Pango.SCALE)
            layout.set_font_description(desc)
            layout.set_text(value, -1)
            return layout.get_pixel_size()

        font = 17
        tw, th = size(text, font)
        while tw > room - (0 if stacked else 38) and font > 11:
            font -= 1
            tw, th = size(text, font)
        badge = 27 if n < 2 else 59
        left = x - (badge + (tw + 8 if text and not stacked else 0)) / 2
        _stroke(cr, left + 13, 187, left + badge - 13, 187, rgb(bg[n]), 1, 26)
        w, h = size(tag, 15)
        cr.set_source_rgb(*rgb(fg[n]))
        cr.move_to(left + (badge - w) / 2, 187 - h / 2)
        PangoCairo.show_layout(cr, layout)
        if text:
            size(text, font)
            cr.set_source_rgb(*painter.ink)
            if stacked:
                cr.move_to(x - tw / 2, 215 - th / 2)
            else:
                cr.move_to(left + badge + 8, 187 - th / 2)
            PangoCairo.show_layout(cr, layout)

    def _draw(self, _widget, cr, width, height):
        if not width or not height:
            return
        cr.save()
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        radius = min(width / 2, height / 2, 18)
        for i, (x, y) in enumerate(
            (
                (width - radius, radius),
                (width - radius, height - radius),
                (radius, height - radius),
                (radius, radius),
            )
        ):
            cr.arc(x, y, radius, (i - 1) * _PI / 2, i * _PI / 2)
        cr.close_path()
        cr.clip()
        scale = min(height / 212, width / 425)
        cr.scale(scale, scale)
        w, h = width / scale, height / scale
        center = w / 2
        span = max(132, min(w * 0.291, 310))
        painter = _Painter(cr, self._style.get_dark())
        stacked = h > 236
        cr.translate(0, (h - (238 if stacked else 212)) / 2)
        painter.backdrop(w, h)
        t = self._progress
        stocks = []
        amounts = []
        pulse = 0.0
        initial = _capacity(math.radians(64))
        for i, sign in enumerate((1, -1)):
            portion = self._fraction if not i else 1 - self._fraction
            duration = 0.295 + 0.13 * portion
            start = 0.24 + i * 0.064
            p = (t - start) / duration
            poured = _smooth(p)
            transferred = _smooth(p - 0.08)
            amounts.append(portion * transferred)
            lift = (
                (_smooth((t - i * 0.064) / 0.24) * (1 - _smooth((t - start - duration - 0.04) / 0.214)))
                if portion
                else 0
            )
            area = initial - 1710 * portion * poured
            angle = _tilt(area) * lift
            rest = center - sign * span
            x = rest + sign * (span - 39) * lift
            y = 38 + 11 * lift - 14 * math.sin(angle) - 8 * math.sin(_PI * lift)
            flow = math.sqrt(math.sin(_PI * p / 1.09) * portion * 1.6) if 0 < p < 1.09 else 0
            pulse = max(pulse, flow)
            painter.shadow(rest, 52, 1 - lift)
            stocks.append((x, y, angle, sign, self._colors[i], area, flow, p, rest))
            if span > 166:
                alpha = (1 - lift) * 0.64
                end = center - sign * 90
                for j in range(4):
                    _oval(cr, end - sign * (17 + j * 10), 98, 2, 2, painter.violet, alpha * (1 - j / 5))
                _stroke(cr, end - 7 * sign, 91, end, 98, painter.violet, alpha, 2.6)
                _stroke(cr, end - 7 * sign, 105, end, 98, painter.violet, alpha, 2.6)
        painter.shadow(center, 67)
        fill = sum(amounts)
        level = 155 - 65 * fill + 1.6 * pulse * math.sin(80 * t)
        reaction = _clamp((t - 0.33) / 0.67)
        combined = _blend(self._colors[0], self._colors[1], amounts[1] / fill if fill else 0)
        mixture = _blend(combined, self._colors[2], _smooth((t - 0.33) / 0.34))
        painter.beaker(center, level, mixture, self._solid, self._gas, t, reaction, pulse)
        room = min(span + 18, 2 * (center - span) - 16)
        for i, (x, y, angle, sign, color, area, flow, p, rest) in enumerate(stocks):
            painter.flask(x, y, angle, sign, color, area)
            painter.jet(
                x + sign * 14 * math.cos(angle), y + 14 * math.sin(angle), sign, color, level, flow, p
            )
            self._caption(cr, painter, rest, self._formulas[i], i, room, stacked)
        self._caption(cr, painter, center, "", 2, span - 8)
        cr.restore()
