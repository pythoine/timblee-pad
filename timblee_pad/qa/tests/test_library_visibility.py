"""Library visibility, placement cycling and real Qt shortcut regressions."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch, PropertyMock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from timblee_pad.app import TimbleePadWindow
    from timblee_pad.runtime_paths import RuntimePaths
    from timblee_pad.templates import default_template_id
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, "PyQt6 unavailable; Library GUI tests not executed")
class LibraryVisibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        runtime = RuntimePaths.detect(Path(__file__).resolve().parents[3] / "main.py")
        runtime = replace(runtime, config_root=self.root / "config")
        self.config = runtime.config_path
        self.config.parent.mkdir()
        self.runtime_patch = patch.object(RuntimePaths, "detect", return_value=runtime)
        self.runtime_patch.start()
        self.addCleanup(self.runtime_patch.stop)
        self.legacy_patch = patch.object(RuntimePaths, "legacy_config_paths", new_callable=PropertyMock, return_value=())
        self.legacy_patch.start()
        self.addCleanup(self.legacy_patch.stop)
        self.windows = []
        self.addCleanup(self.close_windows)

    def close_windows(self):
        for w in self.windows[:]:
            self.close(w)

    def close(self, w):
        if w.tag_library_dialog is not None:
            w.tag_library_dialog.close()
        w.editor.document().setModified(False)
        w.close()
        self.windows.remove(w)
        self.app.processEvents()

    def seed(self, **settings):
        self.config.write_text(json.dumps(settings), encoding="utf-8")

    def saved(self):
        return json.loads(self.config.read_text(encoding="utf-8"))

    def window(self, initial_file=None, *, create=True):
        w = TimbleePadWindow(initial_file)
        self.windows.append(w)
        w.show()
        self.app.processEvents()
        if create and not w.document_active:
            w._create_document("html", default_template_id("html"))
        w.activateWindow()
        self.app.processEvents()
        return w

    def key(self, widget, key, modifier=Qt.KeyboardModifier.NoModifier):
        widget.window().activateWindow()
        widget.setFocus()
        self.app.processEvents()
        QTest.keyClick(widget, key, modifier)
        self.app.processEvents()

    def check_position(self, w, position, visible, floating=False):
        self.assertEqual(w.tag_library_sidebar_position, position)
        self.assertTrue(w.tag_library_sidebar_actions[position].isChecked())
        self.assertEqual(w.tag_library_sidebar.isVisible(), visible)
        if visible:
            self.assertEqual(w.workspace_splitter.indexOf(w.tag_library_sidebar), 0 if position == "left" else 1)
        self.assertEqual(w.tag_library_dialog is not None and w.tag_library_dialog.isVisible(), floating)

    def test_hide_with_close_button_persists_and_restores_when_document_activates(self):
        self.seed(tag_library_sidebar_position="left")
        w = self.window()
        self.check_position(w, "left", True)
        QTest.mouseClick(w.tag_library_sidebar.close_sidebar_button, Qt.MouseButton.LeftButton)
        self.app.processEvents()
        self.check_position(w, "left", False)
        self.assertTrue(self.saved()["tag_library_sidebar_hidden"])
        self.close(w)
        w = self.window(create=False)
        self.assertFalse(w.document_active)
        self.check_position(w, "left", False)
        self.assertFalse(w.library_action.isEnabled())
        self.assertFalse(w.library_cycle_action.isEnabled())
        w._create_document("html", default_template_id("html"))
        self.app.processEvents()
        self.check_position(w, "left", False)
        self.key(w.editor, Qt.Key.Key_F9)
        self.check_position(w, "left", True)
        self.assertFalse(self.saved()["tag_library_sidebar_hidden"])
        self.close(w)
        w = self.window()
        self.check_position(w, "left", True)

    def test_visibility_persists_on_direct_file_launch_and_default_document(self):
        source = self.root / "example.html"
        source.write_text("<p>Hello</p>", encoding="utf-8")
        self.seed(tag_library_sidebar_position="right", tag_library_sidebar_hidden=True)
        w = self.window(source)
        self.check_position(w, "right", False)
        self.key(w.editor, Qt.Key.Key_F9)
        self.check_position(w, "right", True)
        self.key(w.editor, Qt.Key.Key_F9)
        self.check_position(w, "right", False)
        self.close(w)
        data = self.saved()
        data["default_new_type"] = "css"
        data["default_new_template"] = default_template_id("css")
        self.seed(**data)
        w = self.window(create=False)
        self.assertTrue(w.document_active)
        self.assertEqual(w.document_type, "css")
        self.check_position(w, "right", False)

    def test_four_step_cycle_from_editor_and_floating_dialog(self):
        self.seed(tag_library_sidebar_position="left")
        w = self.window()
        self.key(w.editor, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "disabled", False, True)
        self.assertEqual(self.saved()["tag_library_cycle_next_sidebar"], "right")
        self.key(w.tag_library_dialog.panel.search_input, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "right", True)
        self.key(w.editor, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "disabled", False, True)
        self.assertEqual(self.saved()["tag_library_cycle_next_sidebar"], "left")
        self.key(w.tag_library_dialog.panel.search_input, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "left", True)

    def test_cycle_phase_survives_relaunch_and_floating_f9_is_not_sidebar_preference(self):
        self.seed(tag_library_sidebar_position="left")
        w = self.window()
        self.key(w.editor, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "disabled", False, True)
        self.key(w.tag_library_dialog.panel.search_input, Qt.Key.Key_F9)
        self.check_position(w, "disabled", False)
        self.key(w.editor, Qt.Key.Key_F9)
        self.check_position(w, "disabled", False, True)
        self.close(w)
        w = self.window()
        self.check_position(w, "disabled", False)
        self.key(w.editor, Qt.Key.Key_F9, Qt.KeyboardModifier.ShiftModifier)
        self.check_position(w, "right", True)

    def test_unrelated_save_from_stale_window_retains_latest_sidebar_settings(self):
        self.seed(tag_library_sidebar_position="left")
        old, current = self.window(), self.window()
        self.key(current.editor, Qt.Key.Key_F9)
        self.check_position(current, "left", False)
        old.toggle_dark_editor(False)
        self.close(old)
        self.assertTrue(self.saved()["tag_library_sidebar_hidden"])
        self.close(current)
        w = self.window()
        self.check_position(w, "left", False)

    def test_explicit_view_placement_reveals_sidebar_and_legacy_values_default_safely(self):
        self.seed(tag_library_sidebar_position="right", tag_library_sidebar_hidden="false",
                  tag_library_cycle_next_sidebar="invalid")
        w = self.window()
        self.check_position(w, "right", True)
        self.assertEqual(w.tag_library_cycle_next_sidebar, "left")
        w.hide_tag_library_sidebar()
        w.tag_library_sidebar_actions["right"].trigger()
        self.app.processEvents()
        self.check_position(w, "right", True)
        self.assertFalse(self.saved()["tag_library_sidebar_hidden"])

    def test_live_shortcut_inventory_and_menu_only_mode(self):
        self.seed(tag_library_sidebar_position="left", use_app_menu=False)
        w = self.window()
        entries = {label: action.shortcut().toString() for label, action in w._shortcut_catalog()["Library"]}
        self.assertEqual(entries["Library..."], "F9")
        self.assertEqual(entries["Cycle Library Placement"], "Shift+F9")
        self.assertNotIn("Ctrl+L", entries.values())
        self.key(w.editor, Qt.Key.Key_L, Qt.KeyboardModifier.ControlModifier)
        self.check_position(w, "left", True)
        self.key(w.editor, Qt.Key.Key_F9)
        self.check_position(w, "left", False)


if __name__ == "__main__":
    unittest.main()
