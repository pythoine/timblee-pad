#!/usr/bin/env python3
"""Regressions for Timblee Pad 0.2.7 hardening and audit closure."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from timblee_pad.html_tags import COMMON_HTML_TAGS, HTML5_TEMPLATE, TAG_CATEGORIES
from timblee_pad.library_catalog import NON_HTML_LIBRARY_KEYS
from timblee_pad.templates import CURSOR_MARKER, normalise_custom_templates

ROOT = Path(__file__).resolve().parents[3]
PROGRAM_ROOT = ROOT / "timblee_pad"


class AuditClosureTests(unittest.TestCase):
    def test_persisted_templates_allow_zero_or_one_cursor_marker_only(self) -> None:
        items = normalise_custom_templates([
            {"id": "user:zero", "name": "Zero", "language": "html", "content": "<p>Plain</p>"},
            {"id": "user:one", "name": "One", "language": "html", "content": f"<p>{CURSOR_MARKER}</p>"},
            {"id": "user:two", "name": "Two", "language": "html", "content": f"{CURSOR_MARKER}<p>{CURSOR_MARKER}</p>"},
        ])
        self.assertEqual([item.template_id for item in items], ["user:zero", "user:one"])

    def test_non_html_favourites_are_catalogue_derived_not_colon_derived(self) -> None:
        self.assertIn("css:rule", NON_HTML_LIBRARY_KEYS)
        self.assertIn("xml:doctype", NON_HTML_LIBRARY_KEYS)
        self.assertNotIn("foo:bar", NON_HTML_LIBRARY_KEYS)
        app_source = (PROGRAM_ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("self.favourite_tags & NON_HTML_LIBRARY_KEYS", app_source)
        self.assertNotIn('if ":" in key', app_source)
        # Both Merge and Replace branches preserve the derived non-HTML set.
        self.assertGreaterEqual(app_source.count("new_favourites = non_html_favourites |"), 2)

    def test_selectedcontent_is_additive_and_html_catalogue_is_115(self) -> None:
        keys = [spec.key for spec in COMMON_HTML_TAGS]
        self.assertEqual(len(keys), 115)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn("selectedcontent", keys)
        selected = next(spec for spec in COMMON_HTML_TAGS if spec.key == "selectedcontent")
        self.assertEqual(selected.category, "Forms")
        self.assertEqual(selected.opening, "<selectedcontent>")
        self.assertEqual(selected.closing, "</selectedcontent>")

    def test_app_drops_only_the_confirmed_dead_html_catalogue_imports(self) -> None:
        source = (PROGRAM_ROOT / "app.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "timblee_pad.html_tags":
                imported.update(alias.name for alias in node.names)
        self.assertNotIn("HTML5_TEMPLATE", imported)
        self.assertNotIn("TAG_CATEGORIES", imported)
        # Their definitions remain intact for module/tests/internal API compatibility.
        self.assertTrue(HTML5_TEMPLATE.startswith("<!doctype html>"))
        self.assertIn("Forms", TAG_CATEGORIES)

    def test_current_state_security_and_asset_notes_are_version_neutral(self) -> None:
        security = (PROGRAM_ROOT / "docs/SECURITY_AUDIT.md").read_text(encoding="utf-8")
        assets = (PROGRAM_ROOT / "docs/ASSET_NOTES.md").read_text(encoding="utf-8")
        self.assertEqual(security.splitlines()[0], "# Timblee Pad — security and resilience notes")
        self.assertNotIn("0.1.1-exp", security.splitlines()[0])
        self.assertIn("The current Timblee Pad source uses the approved", assets)
        self.assertNotIn("0.1.1-exp1-r1 uses", assets)

    def test_root_readme_028_scoped_reconciliation_is_present(self) -> None:
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Current release: **0.3.3**", text)
        self.assertIn("115 HTML/HTM", text)
        self.assertIn("pythoine/pythoine.github.io/main/screenshots/timblee-pad/launcher.png", text)
        self.assertIn("pythoine/pythoine.github.io/main/screenshots/timblee-pad/editor.png", text)
        self.assertNotIn("## Building the AppImage", text)


if __name__ == "__main__":
    unittest.main()
