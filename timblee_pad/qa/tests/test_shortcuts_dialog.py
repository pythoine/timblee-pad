#!/usr/bin/env python3
"""Regressions for the Nuxpad-format dynamic Keyboard Shortcuts dialog."""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
APP_PATH = ROOT / "timblee_pad" / "app.py"


class ShortcutDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = APP_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

        wanted = {
            "_SHORTCUT_TOKEN_RE",
            "_SHORTCUT_TOKEN_ALIASES",
            "shortcut_tokens",
            "shortcut_query_matches",
        }
        nodes = []
        for node in cls.tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = {target.id for target in targets if isinstance(target, ast.Name)}
                if names & wanted:
                    nodes.append(node)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in wanted:
                nodes.append(node)

        namespace = {"re": re}
        module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
        exec(compile(module, str(APP_PATH), "exec"), namespace)
        cls.shortcut_tokens = staticmethod(namespace["shortcut_tokens"])
        cls.shortcut_query_matches = staticmethod(namespace["shortcut_query_matches"])

    def test_fuzzy_shortcut_matching_accepts_aliases_spacing_and_modifier_order(self) -> None:
        tokens = self.shortcut_tokens("Ctrl+Shift+O")
        self.assertTrue(self.shortcut_query_matches("shift ctrl o", tokens))
        self.assertTrue(self.shortcut_query_matches("Control O Shift", tokens))
        self.assertTrue(self.shortcut_query_matches("ctl+o", tokens))
        self.assertFalse(self.shortcut_query_matches("alt o", tokens))

    def test_dialog_is_live_resizable_and_native_styled(self) -> None:
        start = self.source.index("    def _shortcut_catalog(self)")
        end = self.source.index("    def show_about_dialog(self)", start)
        block = self.source[start:end]
        for fragment in (
            "Search commands or shortcuts",
            "category = QComboBox(dialog)",
            "QTableWidget(len(rows), 2, dialog)",
            "table.setAlternatingRowColors(True)",
            "QKeySequence.SequenceFormat.NativeText",
            "dialog.resize(700, 560)",
            "shortcut_query_matches(query, shortcut_tokens_value)",
        ):
            self.assertIn(fragment, block)
        self.assertNotIn("setStyleSheet(", block)
        self.assertNotIn("setFixedSize(", block)
        self.assertNotIn("setFixedWidth(", block)
        self.assertNotIn("setMinimumWidth(980)", block)

    def test_dialog_inventory_comes_from_live_actions_not_fixed_shortcut_pairs(self) -> None:
        self.assertIn('self.focus_find_action = QAction("Find", self)', self.source)
        self.assertIn('self.clear_search_action = QAction("Clear Search", self)', self.source)
        self.assertIn('"File": collect(self.file_menu)', self.source)
        self.assertIn('"Edit": collect(self.edit_menu)', self.source)
        self.assertIn('"Library": collect(self.tags_menu)', self.source)
        self.assertIn('"Help": collect(self.help_menu)', self.source)


if __name__ == "__main__":
    unittest.main()
