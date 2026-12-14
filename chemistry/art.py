"""Small original pixel sprites, drawn by GTK at the display's scale."""

from __future__ import annotations

import cairo
from gi.repository import Adw, Gtk

INK = "342956"
WHITE = "ffffff"
PURPLE = ("5632c4", "8150f4", "b380ff", "edbaff")
PINK = ("be306f", "f74d89", "ff86a6", "ffd4df")
BLUE = ("2252bc", "2889ff", "59cafd", "b2f6ff")
MINT = ("077a86", "10bead", "45ebc7", "c4ffe8")
GOLD = ("d95c26", "ff9635", "ffd956", "fff2ad")


def rgb(hex_code):
    return tuple(i / 255 for i in bytes.fromhex(hex_code))


class Pixels:
    def __init__(self, cr):
        self.cr = cr
        cr.set_antialias(cairo.ANTIALIAS_NONE)

    def rect(self, x, y, w, h, color, alpha=1):
        self.cr.set_source_rgba(*rgb(color), alpha)
        self.cr.rectangle(x, y, w, h)
        self.cr.fill()

    def star(self, x, y, size, color=WHITE, alpha=1):
        for i in range(-size, size + 1):
            width = size if i == 0 else (1 if abs(i) < size - 1 else 0)
            self.rect(x - width, y + i, 2 * width + 1, 1, color, alpha)

    def grid(self, x, y, pattern, palette):
        for j, line in enumerate(pattern):
            for i, char in enumerate(line):
                if char in palette:
                    self.rect(x + i, y + j, 1, 1, palette[char])

    def bottle(self, x, y, kind, palette, small=False):
        """Draw glass in horizontal slices, from the rim down to the base."""
        deep, mid, light, tint = palette
        r = self.rect
        widths = {
            "cone": [5, 6, 6, 6, 5]
            + [4] * 11
            + [5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13, 14, 14, 14, 14, 13, 12],
            "round": [4, 5, 5, 5, 4]
            + [3] * 6
            + [5, 7, 8, 9, 10, 10, 11, 11, 11, 11, 11, 11, 11, 10, 10, 9, 8, 7, 5],
            "square": [4, 5, 5, 4, 3, 3, 3, 6, 8] + [9] * 12 + [8, 7],
            "mini": [3, 4, 4, 3, 2, 2, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7, 6],
            "ball": [3, 4, 4, 3, 2, 2, 2, 3, 5, 6, 6, 7, 7, 7, 7, 7, 6, 6, 5, 3],
        }[kind]
        fill = {"cone": 23, "round": 18, "square": 12, "mini": 11, "ball": 11}[kind]
        h = len(widths)
        edge = 1 if small else 2
        y -= h
        if not small:
            r(x - 15, y + h, 30, 2, "6244ac", 0.18)
            r(x - 10, y + h, 21, 1, "533998", 0.48)
        for i, w in enumerate(widths):
            u = w - edge
            j = i + y
            r(x - w, j, 2 * w, 1, INK)
            if i == 0 or i >= h - edge or i == (3 if small else 4):
                continue
            if i < fill:
                r(x - u, j, u * 2, 1, "d8f1ff")
                r(x + u - edge, j, edge, 1, "88a5e8")
                if u >= 2:
                    r(x - u, j, edge, 1, WHITE)
                if i in (2, 5) and not small:
                    r(x - u, j, 2 * u, 1, "a7c3f4")
                if i > 5 and not small and i < fill - 1 and i % 9 < 6:
                    r(x - u + 2, j, 1, 1, WHITE)
                if i >= fill - 2:
                    r(x - u, j, 2 * u, 1, tint)
            else:
                r(x - u, j, u * 2, 1, mid if i < h - edge - 2 else deep)
                r(x - u, j, edge, 1, light)
                r(x + u - edge, j, edge, 1, deep)
                if i == fill:
                    r(x - u, j, 2 * u, 1, light)
                if not small and i in (fill + 1, fill + 2):
                    r(x - u + 3, j, u - 1, 1, light)
                if not small and fill + 3 <= i <= fill + 5:
                    r(x - u + 2, j, 2, 1, tint)
                if not small and i == h - edge - 1:
                    r(x - u + 1, j, u + 1, 1, mid)
        if small:
            r(x - 3, y + 13, 1, 2, WHITE)
            r(x + 2, y + 15, 2, 1, light)
            return
        r(x - 3, y + 1, 3, 2, WHITE)
        r(x + 1, y + 2, 2, 1, "6584cf")
        r(x - 1, y + fill - 5, 2, 2, light)
        r(x + 3, y + fill + 2, 2, 2, tint)
        r(x - 1, y + fill + 6, 2, 2, light)
        if kind == "cone":
            self.star(x + 5, y + 32, 2, tint)
            r(x - 6, y + 34, 3, 1, tint)
            r(x - 7, y + 33, 2, 1, tint)
            r(x + 6, y + 36, 3, 1, light)
            r(x - 2, y + 13, 2, 2, mid)

    def bubble(self, x, y, size, color):
        r = self.rect
        r(x - size, y - size + 1, 2 * size + 1, 2 * size - 1, color, 0.82)
        r(x - size + 1, y - size, 2 * size - 1, 2 * size + 1, color, 0.82)
        r(x - size + 1, y - size + 1, size, 1, WHITE)


def _banner(cr, width, height, section, dark):
    colors = {
        "mix": ("eeeaff", "ddd5ff", "ada6fe", "302844", "403264", "6552b2", PURPLE),
        "calc": ("e2f5ff", "c4e7fc", "98bafe", "1f3047", "23436c", "286bb8", BLUE),
        "acid": ("eeeaff", "ddd5ff", "ada6fe", "302844", "403264", "6552b2", PURPLE),
        "base": ("e2f5ff", "bfe6ff", "89b4ff", "1f3047", "23436c", "286bb8", BLUE),
        "heat": ("ffefe9", "ffdac3", "ffb586", "442935", "69373c", "bb6252", GOLD),
        "sol": ("def9f4", "bdecf3", "87c8ef", "143b40", "205262", "3e8498", MINT),
        "color": ("f9e9ff", "eccfff", "b39bff", "3b2648", "582f69", "804ab5", PINK),
    }
    theme = colors[section]
    grad = cairo.LinearGradient(0, 0, width, height * 0.35)
    for stop, c in zip((0, 0.54, 1), theme[3:6] if dark else theme[:3], strict=True):
        grad.add_color_stop_rgb(stop, *rgb(c))
    cr.set_source(grad)
    cr.paint()
    s = min(height / 56, 2.85)
    cr.translate(0, height - 56 * s)
    cr.scale(s, s)
    w = width / s
    p = Pixels(cr)
    # The scene stays right-aligned without stretching the pixel artwork.
    for y in range(3, 56, 6):
        for x in range(4, int(w), 6):
            p.rect(x, y, 0.55, 0.55, "706bce" if not dark else WHITE, 0.13)
    if width < 410:
        p.star(w - 12, 12, 2)
        p.star(w - 19, 8, 1, "ffde82")
        return
    if width < 640:
        cr.translate(w - 23, 0)
        p.bottle(0, 49, "round", theme[-1])
        p.star(-13, 12, 2)
        return
    cr.translate(w, 0)
    # Layers of stepped clouds and highlights on the bench.
    for x, y, size in [
        (-119, 43, 7),
        (-98, 36, 7),
        (-87, 42, 6),
        (-72, 39, 8),
        (-39, 40, 6),
        (-26, 34, 9),
        (-5, 25, 8),
    ]:
        for dy, rw in [(0, 1), (2, 1.65), (5, 2.4), (9, 3.2)]:
            p.rect(
                x - int(rw * size),
                y + dy,
                int(2 * rw * size),
                56 - y - dy,
                "e8dcff" if dark else WHITE,
                0.07 if dark else 0.24,
            )
    p.rect(-114, 49, 114, 7, "6e5ec9", 0.2)
    p.rect(-106, 49, 102, 1, WHITE, 0.53)
    for x, y, size, col in [
        (-128, 27, 2, WHITE),
        (-112, 14, 3, WHITE),
        (-98, 25, 2, "fff6ac"),
        (-78, 9, 1, WHITE),
        (-46, 16, 3, "fff4a8"),
        (-16, 8, 1, WHITE),
        (-13, 32, 2, WHITE),
        (-105, 37, 1, WHITE),
        (-32, 9, 1, WHITE),
        (-71, 22, 1, WHITE),
    ]:
        p.star(x, y, size, col)
    for x, y, size in [
        (-87, 17, 1),
        (-91, 11, 2),
        (-84, 6, 1),
        (-60, 4, 1),
        (-54, 8, 1),
        (-27, 15, 2),
        (-22, 20, 1),
    ]:
        p.bubble(x, y, size, theme[-1][1])
    if section == "mix":
        p.bottle(-107, 47, "round", MINT)
        p.bottle(-71, 47, "square", PINK)
        p.bottle(-26, 49, "cone", PURPLE)
        p.rect(-93, 34, 9, 3, WHITE)
        p.rect(-90, 31, 3, 9, WHITE)
        p.rect(-58, 34, 12, 3, WHITE)
        for i in range(-4, 5):
            p.rect(-47 - abs(i), 35 + i, 3, 1, WHITE)
    else:
        p.bottle(-85, 48, "round", MINT if section != "sol" else BLUE)
        p.bottle(-60, 50, "cone", theme[-1])
        p.bottle(-36, 49, "square", PINK if section != "color" else GOLD)
    for x, y, size in [(-103, 51, 9), (-78, 53, 12), (-49, 52, 4), (-24, 50, 15)]:
        p.rect(x, y, size, 1, WHITE, 0.68)
    p.star(*((-35, 44, 2) if section == "mix" else (-73, 38, 2)))
    p.star(-25, 43, 1)


def _shelf(p, dark):
    """Books and a plant for the foot of the sidebar."""
    r = p.rect
    ink = "77659a" if not dark else "a593d5"
    r(3, 41, 79, 1, ink, 0.55)
    r(10, 42, 64, 1, ink, 0.23)
    for x, y, w, c, t in [
        (32, 34, 40, "8365dc", "bba7ff"),
        (28, 27, 38, "40b9b5", "91e5dc"),
        (34, 20, 35, "e88199", "ffb7bd"),
    ]:
        r(x + 1, y, w - 2, 7, INK)
        r(x, y + 1, w, 5, INK)
        r(x + 1, y + 1, w - 2, 5, c)
        r(x + 2, y + 1, w - 3, 1, t)
        r(x + 8, y + 2, w - 10, 3, "fff9ec")
        r(x + 11, y + 3, w - 13, 1, "e2d5d9")
        r(x + 3, y + 1, 2, 5, t)
    r(56, 29, 3, 7, "dd547a")
    r(56, 35, 1, 2, "dd547a")
    r(58, 35, 1, 2, "dd547a")
    # Stems, leaf edges and veins.
    for i in range(13):
        r(17, 16 + i, 1, 1, "23847f")
        if i < 9:
            r(9 + i, 19 + i, 1, 1, "23847f")
            r(25 - i, 17 + i, 1, 1, "23847f")
    for x, y, sign in ((17, 19, -1), (13, 23, -1), (20, 22, 1), (20, 16, 1)):
        for i, w in enumerate((2, 4, 6, 7, 7, 6, 4, 2)):
            left = x + sign * i // 2 - (w if sign < 0 else 0)
            r(left, y - i, w, 1, "276078")
            if 0 < i < 7:
                r(left + 1, y - i, w - 2, 1, "27b29b")
                r(left + 1, y - i, (w - 2) // 2, 1, "75e4b0")
    for i in range(14):
        w = 10 if i < 4 else 8 - (i - 4) // 4
        r(18 - w, 27 + i, w * 2, 1, INK)
        if i not in (0, 3, 13):
            r(19 - w, 27 + i, w * 2 - 2, 1, "9480db")
            r(19 - w, 27 + i, w + 1, 1, "c4b8ff")
    r(13, 32, 2, 4, WHITE)
    p.star(35, 12, 2, "a58aff")
    p.star(46, 7, 1, "ecaa58")
    p.star(73, 16, 2, "f3b84e")
    p.star(77, 29, 1, "a58aff")


SPRITES = {
    "calc": [
        " xxxxxxxxxxxxxx",
        "xvvvvvvvvvvvvvvx",
        "xvxxxxxxxxxxxxvx",
        "xvxwwwwwwwwwcxvx",
        "xvxwwwwwwwwccxvx",
        "xvxxxxxxxxxxxxvx",
        "xvvvvvvvvvvvvvvx",
        "xvwwwvwwwvwwwvvx",
        "xvwwwvwwwvwwwvvx",
        "xvvvvvvvvvvvvvvx",
        "xvwwwvwwwvyyyvvx",
        "xvwwwvwwwvyyyvvx",
        "xvvvvvvvvvyyyvvx",
        "xvwwwvwwwvyyyvvx",
        "xuwwwuwwwuyyyuux",
        "xuuuuuuuuuuuuuux",
        " xxxxxxxxxxxxxx",
    ],
    "mix": [
        "xxxxxxx  xxxxxxx",
        "xlwwwcx  xlwwwcx",
        " xwwcx    xwwcx ",
        " xwwcx    xwwcx ",
        " xwwcx    xwwcx ",
        " xwwcx    xwwcx ",
        " xwwcx    xwwcx ",
        " xvvvx    xwwcx ",
        " xwvux    xllcx ",
        " xwvux    xwlcx ",
        " xvvux    xwlcx ",
        " xvvux    xllcx ",
        " xvvux    xllcx ",
        " xuvux    xcccx ",
        "  xxx      xxx  ",
    ],
    "heat": [
        "        xx",
        "       xrx",
        "      xrrx",
        "      xrrox",
        "   x  xroox",
        "  xrx xrooox",
        "  xrrxroooox x",
        "  xrorrooooxxrx",
        " xrooooooooorox",
        " xrooooyyooooox",
        "xrooooyyyoooorrx",
        "xroooyyyyyooyorx",
        "xrooyyywyoyyyorx",
        "xrooyywwwyyyyorx",
        " xroyywwwyyyorx",
        "  xroyywyyyorx",
        "   xxroooorxx",
        "     xxxxxx",
    ],
    "color": [
        "       xxx",
        "      xcccx",
        "     xcwwlcx",
        "    xcwwllcbx",
        "    xccllccbx",
        "    xlcccccbbx",
        "    xllccccbbx",
        "  xxllccccbxxbbx",
        " xvvxlcccbxppxxbx",
        "xvvvvlccbxppwwpx",
        "xvwwvxxbxppwwppx",
        "xvvvuuuxppppppdx",
        " xvuuxxpppppddx",
        " xuuuxppdddddxx",
        "  xxuxppdddxx",
        "    xxxxxxx",
    ],
    "sol": [
        "       xx",
        "      xccx",
        "      xccx",
        "     xcllcx",
        "    xclwllcx",
        "   xclwwllccx",
        "  xclwwlllcccx",
        "  xclwlllccccx",
        " xclwwllccccbbx",
        " xclwllcccccbbx",
        " xcllllccccbbbx",
        " xccllccccbbbbx",
        "  xcccccbbbbbx",
        "  xbbbbbbbbbbx",
        "   xbbbbbbbbx",
        "    xxxxxxxx",
    ],
    "saved": [
        "        xx",
        "       xyyx",
        "      xyyyyx",
        "      xywwyx",
        "     xywwyyyx",
        " xxxxxwyyyyyxxxxx",
        "xyywyyyyyyyyyyyyox",
        " xyyyyyyyyyyyyyox",
        "  xyyyyyyyyyyyox",
        "   xyyyyyyyyyox",
        "    xyyyyyyyox",
        "   xyyyyyyyyyox",
        "   xyyyyoxyyyox",
        "  xyyyooxxxyyoox",
        "  xyooxx   xxyox",
        "  xxxx       xxx",
    ],
}
PALETTE = dict(
    x=INK,
    c="438dff",
    l="75d9fa",
    b="5153cb",
    v="b086ff",
    u="8050d4",
    w=WHITE,
    p="ff91c0",
    d="de4f8e",
    r="f04943",
    o="ff9038",
    y="ffdb53",
)


def watch_style(widget, callback, *properties):
    """Only keep style subscriptions while mapped. Pass an unbound callback."""
    style = Adw.StyleManager.get_default()
    handlers = []

    def mapped(target):
        for prop in properties:
            handlers.append(style.connect_object("notify::" + prop, callback, target))
        callback(target)

    def unmapped(_):
        for handler in handlers:
            style.disconnect(handler)
        handlers.clear()

    widget.connect("map", mapped)
    widget.connect("unmap", unmapped)


class Art(Gtk.DrawingArea):
    def __init__(self, kind, size=28, *, banner=False):
        super().__init__(can_target=False, accessible_role=Gtk.AccessibleRole.PRESENTATION)
        self.kind = kind
        self.banner = banner
        if banner:
            self.set_content_height(size)
        else:
            self.set_size_request(size, size if kind != "shelf" else size // 2 + 5)
        self.set_draw_func(Art._draw)
        self._style = Adw.StyleManager.get_default()
        watch_style(self, Art.queue_draw_on_change, "dark")
        self.set_overflow(Gtk.Overflow.HIDDEN)

    def queue_draw_on_change(self, *_):
        self.queue_draw()

    def _draw(self, cr, width, height):
        cr.save()
        dark = self._style.get_dark()
        if self.banner:
            _banner(cr, width, height, self.kind, dark)
        elif self.kind == "shelf":
            cr.translate((width - 172) / 2, height - 90)
            cr.scale(2, 2)
            _shelf(Pixels(cr), dark)
        else:
            unit = min(width, height) / 22
            cr.translate(width / 2, height / 2)
            cr.scale(unit, unit)
            p = Pixels(cr)
            if self.kind in ("acid", "base", "logo"):
                color = {"acid": PINK, "base": BLUE, "logo": PURPLE}[self.kind]
                p.bottle(0, 10, "ball" if self.kind == "base" else "mini", color, True)
                p.star(7, -5, 1, color[1])
                p.rect(-8, -2, 2, 2, color[2])
            else:
                p.grid(-8, -8, SPRITES[self.kind], PALETTE)
        cr.restore()
