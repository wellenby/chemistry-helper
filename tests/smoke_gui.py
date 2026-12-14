"""Integration checks with a real GTK display and disposable user state."""

import gc
import os
import sys
import tempfile
import traceback
import unittest
import weakref
from concurrent.futures import Future
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def descendants(widget):
    child = widget.get_first_child()
    while child:
        yield child
        yield from descendants(child)
        child = child.get_next_sibling()


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        os.environ["XDG_DATA_HOME"] = temp.name
        os.environ["XDG_CONFIG_HOME"] = temp.name
        os.environ["GSETTINGS_BACKEND"] = "memory"
        os.environ["LANGUAGE"] = "ru"
        from gi.repository import Gio

        from main import APP_ID, NAME, Adw, Application, GLib, Gtk, Window

        cls.gl, cls.gtk, cls.adw = GLib, Gtk, Adw
        GLib.set_application_name(NAME)
        GLib.set_prgname(APP_ID)
        cls.app = Application()
        cls.app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
        cls.app.register()
        Gtk.Settings.get_default().set_property("gtk-enable-animations", False)
        cls.win = Window(cls.app)
        cls.win.present()
        cls.addClassCleanup(cls.win.destroy)
        cls.issues = []
        previous = sys.excepthook
        sys.excepthook = lambda *exc: cls.issues.append("".join(traceback.format_exception(*exc)))
        cls.addClassCleanup(setattr, sys, "excepthook", previous)

    def pump(self, delay=80):
        loop = self.gl.MainLoop()
        self.gl.timeout_add(delay, loop.quit)
        loop.run()

    def tearDown(self):
        if self.win.get_visible_dialog():
            self.win.get_visible_dialog().close()
        self.pump()
        errors = self.issues[:]
        self.issues.clear()
        self.assertFalse(errors, "\n".join(errors))

    def test_sidebar_and_catalog(self):
        from chemistry.model import CATALOG, Criteria

        w = self.win
        for key, btn in w.buttons.items():
            btn.emit("clicked")
            self.pump()
            self.assertEqual(w.section, key)
            self.assertTrue(btn.get_active())
        for item in CATALOG.values():
            w.open_item(item)
            self.assertEqual(w.pages[w.section].item, item)
        w.show_page("acid")
        page = w.pages["acid"]
        page.filters.set_criteria(Criteria(3, True))
        self.assertFalse(page.items)
        self.assertFalse(page.next.get_sensitive())
        self.assertIsNone(page.scale.value)
        page.reset()
        self.assertEqual(len(page.items), 18)
        page.next.emit("clicked")
        self.assertEqual(page.index, 1)
        page.prev.emit("clicked")
        self.assertEqual(page.index, 0)
        page.matches.emit("clicked")
        self.pump()
        self.assertIsNotNone(w.get_visible_dialog())

    def test_search_and_transfer(self):
        w = self.win
        w.lookup_action("search").activate(None)
        self.pump()
        entry = next(
            child
            for child in descendants(w.get_visible_dialog())
            if isinstance(child, self.gtk.SearchEntry)
        )
        entry.set_text("H₃PO₄")
        self.pump(130)
        entry.emit("activate")
        self.pump()
        page = w.pages["acid"]
        self.assertEqual(page.item.key, "phosphoric")
        w.details(page.item, 0.001)
        self.pump()
        send = next(
            child
            for child in descendants(w.get_visible_dialog())
            if isinstance(child, self.gtk.Button) and child.get_label() == "В раствор A"
        )
        send.emit("clicked")
        self.pump()
        self.assertEqual(w.lab.a.read()[:2], ("phosphoric", 0.001))
        self.assertEqual(w.section, "mix")

    def ready(self):
        for _ in range(180):
            lab = self.win.lab
            if lab.snapshot:
                return lab.snapshot[1]
            if lab.error.get_visible():
                self.fail(lab.error.get_label())
            self.pump(60)
        self.fail("Calculation timed out")

    def test_mixing_and_validation(self):
        w = self.win
        w.show_page("mix")
        lab = w.lab
        lab.example(4)
        lab.method.set_selected(1)
        lab.a.conc.set_text("0,01")
        lab.b.volume.set_text("0")
        self.assertIsNone(lab.snapshot)
        self.assertFalse(lab.results.get_visible())
        lab.b.volume.set_text("25")
        self.assertAlmostEqual(self.ready().ph, 8.2287, places=4)
        lab.method.set_selected(2)
        self.assertAlmostEqual(self.ready().ph, 8.195943, places=5)
        lab.set_stock("B", "water")
        self.assertFalse(lab.b.conc.get_sensitive())
        self.assertEqual(lab.b.read()[1], 0.0)
        lab.set_stock("B", "sodium-hydroxide")
        self.assertTrue(lab.b.conc.get_sensitive())
        self.assertAlmostEqual(lab.b.read()[1], 0.01)
        self.ready()
        lab.details()
        self.pump()
        self.assertIsNotNone(w.get_visible_dialog())

    def test_native_mixing(self):
        w = self.win
        w.show_page("mix")
        lab = w.lab
        lab.example(0)
        self.assertIn("Cu(OH)2", self.ready().solids)
        self.assertTrue(lab.scene._solid)
        lab.example(1)
        self.assertGreater(self.ready().gas, 0)
        self.assertTrue(lab.scene._gas)
        self.assertFalse(lab.scene._solid)
        lab.temp.set_text("55")
        self.pump(135)
        lab.temp.set_text("5")
        self.assertIsNone(lab.snapshot)
        self.assertEqual(self.ready().temp, 5)
        self.assertFalse(lab.scene._gas)
        self.assertGreater(lab.curve._neutral, 7)
        lab.example(2)
        self.ready()
        self.assertIn("C₇H₄O₃", lab.eq.get_label())
        lab.example(3)
        self.assertIn("Calcite", self.ready().solids)
        lab.example(5)
        lab.temp.set_text("80")
        self.assertLess(self.ready().ph, 6.3)
        for t in ["81", "4", "25 C", "NaN", ""]:
            lab.temp.set_text(t)
            self.assertIsNone(lab.snapshot)
            self.assertTrue(lab.error.get_visible())
        lab.example(0)
        self.ready()
        lab.details()
        self.pump()
        self.assertIsNotNone(w.get_visible_dialog())

    def test_language_and_saved_settings(self):
        from chemistry.picker import find_stocks
        from chemistry.stocks import STOCK_MAP
        from chemistry.storage import Preferences
        from chemistry.window import LIBRARY, find_all

        w = self.win
        w.show_page("mix")
        w.lab.example(2)
        w.lab.temp.set_text("31,5")
        self.assertEqual(len(LIBRARY), 241)
        self.assertEqual(len(find_stocks()), 222)
        for lang, theme in (("en", "dark"), ("ru", "light"), ("en", "system"), ("ru", "system")):
            old = w.lab
            for name, value in (("theme", theme), ("language", lang)):
                w.lookup_action(name).change_state(self.gl.Variant("s", value))
            for _ in range(60):
                self.pump(50)
                if old is not w.lab:
                    break
            self.assertIsNot(old, w.lab)
            lab = w.lab
            prefs = Preferences(w.preferences.path)
            self.assertEqual((prefs.theme, prefs.language), (theme, lang))
            self.assertEqual(self.ready().temp, 31.5)
            self.assertEqual(lab.b.key, "sodium-salicylate")
            name = STOCK_MAP[lab.b.key]
            self.assertEqual(lab.b.chemical.get_label(), name.en if lang == "en" else name.ru)
            self.assertEqual(lab.temp.get_text(), "31.5" if lang == "en" else "31,5")
            self.assertEqual(find_all("NaC₇H₅O₃")[0].key, lab.b.key)
            self.assertEqual(find_stocks("салицилат натрия")[0].key, lab.b.key)
            self.assertEqual(find_stocks("sodium salicylate")[0].key, lab.b.key)

    def test_stock_picker(self):
        w = self.win
        w.show_page("mix")
        w.lab.a.pick.emit("clicked")
        self.pump()
        entry = next(c for c in descendants(w.get_visible_dialog()) if isinstance(c, self.gtk.SearchEntry))
        entry.set_text("NiCl₂")
        entry.emit("activate")
        self.pump()
        self.assertEqual(w.lab.a.key, "nickel-chloride")
        self.assertEqual(w.lab.method.get_selected(), 0)
        self.ready()

    def test_favorites_round_trip(self):
        from chemistry.storage import Favorites

        w = self.win
        w.show_page("acid")
        page = w.pages["acid"]
        page.star.emit("clicked")
        self.assertIn(page.item.key, Favorites(w.favorites.path).keys)
        w.show_page("saved")
        self.pump()
        self.assertTrue(w.badge.get_visible())
        w.toggle(page.item)
        self.assertFalse(w.badge.get_visible())

    def test_calculations(self):
        w = self.win
        w.show_page("calc")
        for i, expected in enumerate(("1,461 г", "10 мл", "0,0125 моль/л")):
            w.calc.selector.set_selected(i)
            self.pump()
            self.assertEqual(w.calc.answer.get_label(), expected)
        w.calc.entries[2][-1].set_text("2,1")
        self.assertFalse(w.calc.copy.get_sensitive())
        w.calc.entries[2][-1].set_text("1")
        self.assertTrue(w.calc.copy.get_sensitive())

    def test_padded_pastes_are_rejected(self):
        w = self.win
        w.show_page("calc")
        w.calc.selector.set_selected(0)
        formula, concentration, *_ = w.calc.entries[0]
        for field in (formula, concentration):
            original = field.get_text()
            field.set_text(original.ljust(field.get_max_length()) + "invalid")
            self.assertFalse(w.calc.copy.get_sensitive())
            self.assertEqual(w.calc.answer.get_label(), "—")
            field.set_text(original)
            self.assertTrue(w.calc.copy.get_sensitive())
        w.show_page("mix")
        lab = w.lab
        lab.example(0)
        for field in (lab.temp, lab.a.volume, lab.b.conc):
            original = field.get_text()
            field.set_text(original.ljust(field.get_max_length()) + "invalid")
            self.assertIsNone(lab.snapshot)
            self.assertTrue(lab.error.get_visible())
            field.set_text(original)
        self.ready()

    def test_closed_dialogs_release_widgets(self):
        from chemistry.art import Art

        w = self.win
        w.show_page("mix")
        for open_dialog in (w.find, lambda: w.lab.a.pick.emit("clicked")):
            open_dialog()
            self.pump()
            dialog = w.get_visible_dialog()
            refs = [weakref.ref(dialog)]
            refs.extend(
                weakref.ref(child)
                for child in descendants(dialog)
                if isinstance(child, (self.gtk.SearchEntry, Art))
            )
            self.assertGreater(len(refs), 1)
            dialog.close()
            del dialog
            self.pump()
            gc.collect()
            self.assertFalse(any(ref() is not None for ref in refs))

    def test_late_result_and_launch_failure(self):
        from chemistry.lab import EXECUTOR

        self.win.show_page("mix")
        lab = self.win.lab
        lab.example(4)
        lab.method.set_selected(1)
        self.ready()
        previous = lab.snapshot[1:]
        stale = Future()
        stale.set_running_or_notify_cancel()
        with patch.object(EXECUTOR, "submit", return_value=stale):
            lab.a.volume.set_text("30")
            self.pump(210)
            self.assertIs(lab._task, stale)
        lab.a.volume.set_text("0")
        stale.set_result(previous)
        self.pump()
        self.assertIsNone(lab.snapshot)
        self.assertFalse(lab.results.get_visible())
        self.assertTrue(lab.error.get_visible())
        with patch.object(EXECUTOR, "submit", side_effect=RuntimeError("no threads")):
            lab.a.volume.set_text("25")
            self.pump(210)
            self.assertTrue(lab.error.get_visible())
            self.assertFalse(lab.spinner.get_spinning())
            self.assertIsNone(lab.snapshot)
        lab.example(0)
        self.ready()

    def test_export_snapshot_and_write_error(self):
        from gi.repository import Gio

        from chemistry.thermo import report

        self.win.show_page("mix")
        lab = self.win.lab
        lab.example(1)
        self.ready()
        expected = report(*lab.snapshot).encode("utf-8-sig")
        with (
            tempfile.TemporaryDirectory() as directory,
            patch("chemistry.lab.Gtk.FileDialog") as dialog,
            patch.object(self.win, "toast") as toast,
        ):
            target = Path(directory) / "mixture.csv"
            other = Path(directory) / "other"
            other.write_text("unchanged", encoding="utf-8")
            target.symlink_to(other)
            chooser = dialog.return_value
            lab.export()
            callback = chooser.save.call_args.args[2]
            # Change the inputs while the chooser still owns the original snapshot.
            lab.temp.set_text("invalid")
            for location in (target, Path(directory)):
                chooser.save_finish.return_value = Gio.File.new_for_path(str(location))
                callback(chooser, None)
                self.assertFalse(lab.save.get_sensitive())
                for _ in range(60):
                    self.pump(30)
                    if lab.save.get_sensitive():
                        break
                self.assertTrue(lab.save.get_sensitive())
            self.assertEqual(toast.call_args_list[0].args[0], "Расчёт сохранён")
            self.assertEqual(toast.call_args_list[1].args[0], "Не удалось записать файл CSV")
            self.assertEqual(other.read_text(encoding="utf-8"), "unchanged")
            self.assertFalse(target.is_symlink())
            self.assertEqual(target.read_bytes(), expected)
            self.assertEqual(target.stat().st_mode & 0o077, 0)
        lab.example(0)

    def test_warning_visible_and_exported(self):
        from dataclasses import replace

        from chemistry.thermo import report

        self.win.show_page("mix")
        lab = self.win.lab
        lab.example(0)
        self.ready()
        args, result, points = lab.snapshot
        warned = replace(result, warnings=True)
        lab.render(args, warned, points)
        self.assertTrue(lab.warning.get_label().startswith("Предупреждение PHREEQC"))
        self.assertTrue(lab.warning.has_css_class("warning"))
        self.assertIn("mixture,solver_warning,1,", report(args, warned, points))
        lab.render(args, result, points)
        self.assertFalse(lab.warning.has_css_class("warning"))
        self.assertIn("mixture,solver_warning,0,", report(args, result, points))

    def test_styles(self):
        w = self.win
        style = self.adw.StyleManager.get_default()
        style.set_color_scheme(self.adw.ColorScheme.FORCE_DARK)
        self.pump()
        self.assertTrue(w.has_css_class("dark"))
        style.set_color_scheme(self.adw.ColorScheme.FORCE_LIGHT)
        self.pump()
        self.assertFalse(w.has_css_class("dark"))
        w.about()
        self.pump()
        self.assertIsNotNone(w.get_visible_dialog())


if __name__ == "__main__":
    unittest.main(verbosity=2)
