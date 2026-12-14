#!/usr/bin/python3
"""Run the Chemistry Helper GNOME application."""

import os
import sys

if sys.version_info < (3, 11):
    language = os.environ.get("LANGUAGE") or os.environ.get("LANG", "")
    sys.exit(
        "Нужен Python версии 3.11 или новее."
        if language.startswith("ru")
        else "Python 3.11 or later is required."
    )

from chemistry import APP_ID, VERSION
from chemistry.i18n import configure, native_language, tr
from chemistry.storage import Preferences, migrate_legacy

if __name__ == "__main__" and sys.argv[1:] == ["--version"]:
    print(f"Chemistry Helper {VERSION}")
    sys.exit(0)

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("PangoCairo", "1.0")
    gi.require_foreign("cairo")
    from gi.repository import Adw, Gdk, GLib, Gtk
except (ValueError, ImportError) as error:
    configure(Preferences().language)
    sys.exit(
        tr(
            "Не удалось загрузить графические библиотеки. {0}\n"
            "Fedora — sudo dnf install python3-gobject python3-cairo gtk4 libadwaita",
            error,
        )
    )

if Gtk.get_minor_version() < 16 or Adw.get_minor_version() < 6:
    configure(Preferences().language)
    sys.exit(tr("Для запуска нужны GTK 4.16+ и Libadwaita 1.6+."))

from chemistry.window import ASSETS, NAME, Window


class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Adw.Application.do_startup(self)
        display = Gdk.Display.get_default()
        theme = Gtk.IconTheme.get_for_display(display)
        theme.add_search_path(str(ASSETS))
        Gtk.Window.set_default_icon_name(APP_ID if theme.has_icon(APP_ID) else "chemistry-helper")
        css = Gtk.CssProvider()
        css.load_from_path(str(ASSETS / "style.css"))
        Gtk.StyleContext.add_provider_for_display(display, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        window = self.get_active_window() or Window(self)
        window.present()


if __name__ == "__main__":
    migrate_legacy()
    native_language(Preferences().language)
    if not Gtk.init_check() or Gdk.Display.get_default() is None:
        sys.exit("Нет графического сеанса." if Preferences().language == "ru" else "No graphical session.")
    GLib.set_application_name(NAME)
    GLib.set_prgname(APP_ID)
    sys.exit(Application().run(sys.argv))
