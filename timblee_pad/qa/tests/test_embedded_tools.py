#!/usr/bin/env python3
"""Static regressions for Timblee Pad 0.2.5 embedded-tool completeness."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROGRAM_ROOT = ROOT / "timblee_pad"
APP_PATH = PROGRAM_ROOT / "app.py"


class EmbeddedToolCompletenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = APP_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_properties_uses_document_state_while_file_actions_use_file_state(self) -> None:
        start = self.source.index("    def _update_file_action_state(self) -> None:")
        end = self.source.index("    @staticmethod\n    def _format_file_size", start)
        block = self.source[start:end]
        self.assertIn("self.properties_action.setEnabled(has_document)", block)
        self.assertNotIn("self.properties_action,\n            self.external_action", block)
        for name in (
            "self.external_action",
            "self.rename_action",
            "self.delete_action",
            "self.duplicate_file_action",
            "self.folder_action",
        ):
            self.assertIn(name, block)
        self.assertIn("action.setEnabled(has_file)", block)

    def test_failed_initial_file_load_falls_back_to_startup_without_file(self) -> None:
        fragment = (
            "if initial_file is not None:\n"
            "            if not self.load_file(initial_file, check_changes=False):\n"
            "                self._handle_startup_without_file()\n"
            "        else:\n"
            "            self._handle_startup_without_file()"
        )
        self.assertIn(fragment, self.source)

    def test_templates_use_current_document_or_start_screen_context(self) -> None:
        self.assertIn("def _template_context_language(self) -> str:", self.source)
        self.assertIn("if self.document_active and self.document_type in DOCUMENT_PROFILES:", self.source)
        self.assertIn('language = str(self.start_type_combo.currentData() or "html")', self.source)
        self.assertIn("language = self._template_context_language()", self.source)
        self.assertIn("lambda _index: self._refresh_templates_menu()", self.source)

    def test_template_manager_receives_initial_language_context(self) -> None:
        self.assertIn(
            'def __init__(self, window: "TimbleePadWindow", initial_language: str = "html") -> None:',
            self.source,
        )
        self.assertIn("initial_index = self.language_combo.findData(initial_language)", self.source)
        self.assertIn("TemplateManagerDialog(self, self._template_context_language()).exec()", self.source)

    def test_default_new_document_form_fields_expand_natively(self) -> None:
        start = self.source.index("class DefaultNewDocumentDialog(QDialog):")
        end = self.source.index("class TemplateManagerDialog(QDialog):", start)
        block = self.source[start:end]
        self.assertIn(
            "form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)",
            block,
        )
        self.assertGreaterEqual(
            block.count("setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)"),
            2,
        )
        self.assertNotIn("setStyleSheet(", block)


    def test_documentation_targets_public_root_readme(self) -> None:
        start = self.source.index("    def _documentation_path(self) -> Path | None:")
        end = self.source.index("    def open_documentation(self) -> bool:", start)
        block = self.source[start:end]
        self.assertIn('self.runtime_paths.launcher_root / "README.md"', block)
        self.assertIn('self.runtime_paths.package_root.parent / "README.md"', block)
        self.assertNotIn('/ "docs" / "README.md"', block)

    def test_shortcuts_dialog_uses_live_search_action_for_clear_search(self) -> None:
        self.assertIn('self.clear_search_action = QAction("Clear Search", self)', self.source)
        self.assertIn('self.clear_search_action.setShortcut(QKeySequence("Esc"))', self.source)
        self.assertIn('def _shortcut_catalog(self)', self.source)
        self.assertIn('self.clear_search_action,', self.source)


if __name__ == "__main__":
    unittest.main()
