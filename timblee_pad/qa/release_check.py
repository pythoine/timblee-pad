#!/usr/bin/env python3
"""Static release checks for Timblee Pad 0.3.3 Library corrective."""

from __future__ import annotations

import ast
import hashlib
import runpy
import re
import sys
from pathlib import Path

PROGRAM_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = PROGRAM_ROOT.parent
MANIFEST = PROGRAM_ROOT / "SOURCE_MANIFEST.sha256"


def fail(message: str) -> None:
    raise SystemExit(f"release check failed: {message}")


def require(text: str, fragment: str, label: str) -> None:
    if fragment not in text:
        fail(f"{label} missing: {fragment}")


def forbid(text: str, fragment: str, label: str) -> None:
    if fragment in text:
        fail(f"{label} still contains: {fragment}")


def source_files() -> list[Path]:
    files = [PROJECT_ROOT / "main.py"]
    files.extend(
        path
        for path in PROGRAM_ROOT.rglob("*.py")
        if "build" not in path.parts
        and "dist" not in path.parts
        and "__pycache__" not in path.parts
    )
    return sorted(files)


def manifest_files() -> list[Path]:
    return sorted(
        path
        for path in PROJECT_ROOT.rglob("*")
        if path.is_file()
        and path != MANIFEST
        and ".git" not in path.parts
        and "build" not in path.parts
        and "dist" not in path.parts
        and "__pycache__" not in path.parts
        and path.suffix not in {".pyc", ".pyo"}
    )


def main() -> int:
    root_entries = {path.name for path in PROJECT_ROOT.iterdir()}
    if root_entries != {"README.md", "main.py", "LICENSE", "suite-pythoine-component.json", "timblee_pad"}:
        fail(
            "portable root must contain only README.md, main.py, LICENSE, suite-pythoine-component.json and timblee_pad/; "
            f"found {sorted(root_entries)}"
        )

    generated = [
        path
        for path in PROJECT_ROOT.rglob("*")
        if "build" not in path.parts
        and "dist" not in path.parts
        and ".git" not in path.parts
        and (path.name == "__pycache__" or path.suffix in {".pyc", ".pyo"})
    ]
    if generated:
        fail(f"generated Python cache remains: {generated[0].relative_to(PROJECT_ROOT)}")

    for path in source_files():
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:
            fail(f"Python syntax error in {path.relative_to(PROJECT_ROOT)}: {error}")

    init_source = (PROGRAM_ROOT / "__init__.py").read_text(encoding="utf-8")
    app_source = (PROGRAM_ROOT / "app.py").read_text(encoding="utf-8")
    editor_source = (PROGRAM_ROOT / "code_editor.py").read_text(encoding="utf-8")
    tags_source = (PROGRAM_ROOT / "html_tags.py").read_text(encoding="utf-8")
    tag_io_source = (PROGRAM_ROOT / "tag_io.py").read_text(encoding="utf-8")
    profiles_source = (PROGRAM_ROOT / "document_profiles.py").read_text(encoding="utf-8")
    templates_source = (PROGRAM_ROOT / "templates.py").read_text(encoding="utf-8")
    library_source = (PROGRAM_ROOT / "library_catalog.py").read_text(encoding="utf-8")
    launcher_source = (PROGRAM_ROOT / "runtime_launcher.py").read_text(encoding="utf-8")
    paths_source = (PROGRAM_ROOT / "runtime_paths.py").read_text(encoding="utf-8")
    main_source = (PROJECT_ROOT / "main.py").read_text(encoding="utf-8")

    require(main_source, "from timblee_pad import APP_NAME, APP_VERSION", "portable launcher")
    require(main_source, "from timblee_pad.app import main as gui_main", "portable launcher")
    require(init_source, 'APP_NAME = "Timblee Pad"', "package identity")
    require(init_source, 'APP_VERSION = "0.3.3"', "package version")
    component_path = PROJECT_ROOT / "suite-pythoine-component.json"
    if not component_path.is_file():
        fail("suite-pythoine-component.json is missing")
    import json
    component = json.loads(component_path.read_text(encoding="utf-8"))
    if component.get("id") != "timblee-pad" or component.get("version") != "0.3.3":
        fail("Suite component identity/version mismatch")
    profile_namespace = runpy.run_path(str(PROGRAM_ROOT / "document_profiles.py"))
    expected_component_extensions = [
        suffix
        for key in profile_namespace["DOCUMENT_TYPE_ORDER"]
        for suffix in profile_namespace["DOCUMENT_PROFILES"][key].extensions
    ]
    if component.get("extensions") != expected_component_extensions:
        fail(
            "Suite component routing does not match Timblee document profiles; "
            f"found {component.get('extensions')!r}, expected {expected_component_extensions!r}"
        )
    if component.get("description") != "A lightweight HTML, CSS and XML source editor.":
        fail("Suite component description does not match Timblee document scope")
    if component.get("tagline") != "Friendly. Fast. Focused.":
        fail("Suite component tagline mismatch")
    if component.get("repository") != "https://github.com/pythoine/timblee-pad":
        fail("Suite component repository mismatch")
    if component.get("desktop_id") != "timbleepad":
        fail("Suite desktop_id must preserve the established timbleepad desktop basename")
    if component.get("appstream_id") != "io.github.brunonlinespace.timbleepad":
        fail("Suite appstream_id must preserve the established reverse-DNS AppStream identity")
    for obsolete in (
        "TIMBLEEPAD_APPIMAGE_THEME",
        "--appimage-theme",
        "appimage_theme_paths",
        "breeze-dark.qss",
        "breeze-light.qss",
    ):
        if obsolete in app_source or obsolete in paths_source:
            fail(f"obsolete factory/AppImage appearance dependency remains: {obsolete}")
    require(app_source, '<b>Friendly. Fast. Focused.</b>', "Pad-family slogan")
    require(app_source, "Bruno Machado ", "About publisher attribution")
    require(app_source, "brunonlinespace</a>)", "About linked publisher handle")
    forbid(app_source, "https://github.com/brunonlinespace/</a>]<br>", "dedicated About publisher-link line")
    require(app_source, "Celebrating Tim Berners-Lee\'s contribution to the world.", "About tribute sentence")
    require(app_source, "<a href=\'https://github.com/pythoine/sheepy-pad\'>Sheepy Pad</a>", "About Sheepy Pad link")
    require(app_source, 'SUPPORTED_WEB_SUFFIXES = SUPPORTED_SOURCE_SUFFIXES', "document-profile file scope")
    require(app_source, 'self.properties_action.setEnabled(has_document)', "unsaved-document Properties availability")
    require(app_source, 'if not self.load_file(initial_file, check_changes=False):', "failed initial-file startup fallback")
    require(app_source, 'def _template_context_language(self) -> str:', "shared template context helper")
    require(app_source, 'TemplateManagerDialog(self, self._template_context_language()).exec()', "Template Manager context")
    require(app_source, 'lambda _index: self._refresh_templates_menu()', "Start-screen Templates context refresh")
    require(app_source, 'self.clear_search_action = QAction("Clear Search", self)', "live Clear Search action label")
    require(app_source, 'addMenu("&Library")', "Library menu")
    require(app_source, '"Preview in default browser"', "browser preview")
    require(app_source, '"Preview", self.preview_in_default_browser', "compact Preview toolbar button")
    require(app_source, '"Duplicate Line / Selection"', "reviewed duplicate-line label")
    require(app_source, '"Delete Line"', "delete-line action")
    require(app_source, 'QKeySequence("Ctrl+Shift+K")', "delete-line shortcut")
    require(editor_source, "def delete_current_line", "delete-line implementation")
    for fragment in (
        "self.setCenterOnScroll(False)",
        "def _resize_gutter_above_horizontal_scrollbar(self) -> None:",
        "horizontal = self.horizontalScrollBar()",
        "gutter_height = max(0, gutter_height - horizontal.height())",
        "self.centerCursor()",
    ):
        if fragment not in editor_source:
            fail(f"0.2.3 editor scrolling/gutter corrective missing: {fragment}")
    if "self.setCenterOnScroll(True)" in editor_source:
        fail("legacy global center-on-scroll remains enabled")
    forbid(app_source, "document_type_button", "removed permanent Document Type toolbar shortcut")
    menu_index = app_source.find("primary_layout.addWidget(self.menu_buttons_container)")
    preview_index = app_source.find("primary_layout.addWidget(self.preview_button)")
    if not (0 <= menu_index < preview_index):
        fail("Toolbar order must keep menus/Help before Preview")
    forbid(app_source, "document_check_label", "removed document-check status-bar surface")
    forbid(app_source, "document_check_summary", "removed document-check state")
    forbid(app_source, "Type OK", "removed type-validation claim")
    require(app_source, '"Library..."', "tag library")
    require(app_source, '"My Favourites"', "tag favourites")
    require(app_source, '"Remove Custom HTML Tag..."', "HTML custom-tag removal action")
    require(app_source, '"Import HTML Tags..."', "HTML tag import action")
    require(app_source, '"Export HTML Tags..."', "HTML tag export action")
    require(app_source, "def import_tags", "tag import implementation")
    require(app_source, "def export_tags", "tag export implementation")
    require(app_source, 'class TagLibraryPanel(QWidget)', "shared tag library panel")
    require(app_source, 'sidebar_mode: bool = False', "sidebar-specific Library mode")
    require(app_source, 'self.catalog_combo = QComboBox(self)', "sidebar Library catalogue dropdown")
    require(app_source, 'self.close_sidebar_button.setText("×")', "sidebar close control")
    require(app_source, 'base = ("All", *self.window.library_categories())', "All-first fallback Library catalogue")
    require(app_source, 'return ("Favourites", *base) if has_favourites else base', "conditional Favourites Library catalogue")
    require(app_source, 'self.catalog_combo.currentText() or categories[0]', "empty-favourites sidebar default to All")
    require(app_source, 'self.favourites_menu.menuAction().setVisible(bool(specs))', "hide empty Favourites menu")
    forbid(app_source, 'No favourites for this document type', "empty Favourites placeholder")
    require(app_source, 'self.tabs = QTabWidget(self)', "floating Library tabs retained")
    require(app_source, '"left": "Left Sidebar"', "left Library label")
    require(app_source, '"right": "Right Sidebar"', "right Library label")
    require(app_source, '"disabled": "Floating Only"', "floating-only Library label")
    require(app_source, 'self.view_menu.addMenu("Library")', "Library view menu")
    require(app_source, 'self.workspace_splitter = QSplitter(Qt.Orientation.Horizontal, self)', "resizable library/editor splitter")
    require(app_source, 'self.workspace_host = QStackedWidget(self)', "shared Start/editor workspace slot")
    require(app_source, 'self.workspace_host.setCurrentWidget(self.start_panel)', "Start panel workspace switch")
    require(app_source, 'self.workspace_host.setCurrentWidget(self.editor)', "document workspace switch")
    require(app_source, 'self.document_column_layout.addWidget(self.bottom_search)', "split Find inside editor column")
    require(app_source, 'self.workspace_splitter.insertWidget(0, sidebar)', "left sidebar split placement")
    require(app_source, 'self.workspace_splitter.insertWidget(1, content)', "left sidebar editor-column placement")
    forbid(app_source, 'self.main_layout.addWidget(self.bottom_search)', "full-width split Find placement")
    require(app_source, '"Dark Editor"', "independent dark-editor toggle")
    require(app_source, 'self.dark_editor = True', "dark-editor default")
    require(app_source, 'boolean_value("dark_editor", True)', "dark-editor preference load")
    require(app_source, '"dark_editor": self.dark_editor', "dark-editor preference save")
    require(app_source, 'self.view_menu.addMenu("App Drag-and-Drop")', "App Drag-and-Drop submenu")
    require(app_source, '"active_window": "Opens on Active Window"', "active-window drag/drop label")
    require(app_source, '"new_window": "Opens on New Window"', "new-window drag/drop label")
    require(app_source, '"tag_library_sidebar_position": self.tag_library_sidebar_position', "sidebar preference")
    require(app_source, "if not self.sidebar_mode:", "sidebar-only compact control guard")
    require(app_source, "def hide_tag_library_sidebar(self) -> None:", "persistent sidebar close")
    require(app_source, "def toggle_library_visibility(self) -> None:", "preference-aware Library toggle")
    require(app_source, 'boolean_value("tag_library_sidebar_hidden", False)', "sidebar visibility preference load")
    require(app_source, '"tag_library_sidebar_hidden": self.tag_library_sidebar_hidden', "sidebar visibility preference save")
    require(app_source, '"tag_library_cycle_next_sidebar": self.tag_library_cycle_next_sidebar', "sidebar cycle preference save")
    require(app_source, 'QKeySequence("F9")', "Library F9 shortcut")
    require(app_source, 'QKeySequence("Shift+F9")', "Library placement cycle shortcut")
    forbid(app_source, 'QKeySequence("Ctrl+L")', "retired Library shortcut")
    require(app_source, "self.addAction(window.library_cycle_action)", "floating Library cycle action")
    require(app_source, 'QKeySequence("Ctrl+Shift+E")', "external-editor shortcut")
    require(app_source, 'QKeySequence("F2")', "rename shortcut")
    require(app_source, 'QKeySequence("Ctrl+Shift+D")', "duplicate-file shortcut")
    require(app_source, 'QKeySequence("Ctrl+Shift+O")', "containing-folder shortcut")
    forbid(app_source, "Ctrl+Alt", "retired Ctrl+Alt shortcuts")
    forbid(app_source, "Ctrl+Delete", "retired Delete File shortcut")
    shortcut_start = app_source.find("    def _shortcut_catalog(self)")
    shortcut_end = app_source.find("    def show_about_dialog(self)", shortcut_start)
    shortcut_block = app_source[shortcut_start:shortcut_end]
    for fragment, label in (
        ("Search commands or shortcuts", "shortcut search box"),
        ('category = QComboBox(dialog)', "native shortcut category combo"),
        ('QTableWidget(len(rows), 2, dialog)', "dynamic shortcut table"),
        ('table.setAlternatingRowColors(True)', "native alternating shortcut rows"),
        ('shortcut_query_matches(query, shortcut_tokens_value)', "fuzzy shortcut filtering"),
        ('QKeySequence.SequenceFormat.NativeText', "native shortcut text"),
        ('dialog.resize(700, 560)', "resizable Nuxpad-format shortcut dialog"),
        ('"Library": collect(self.tags_menu)', "live Library shortcut inventory"),
        ('"Search": [', "live standalone search shortcut inventory"),
    ):
        require(shortcut_block, fragment, label)
    for forbidden in ("setStyleSheet(", "setFixedSize(", "setFixedWidth(", "setMinimumWidth(980)"):
        forbid(shortcut_block, forbidden, "non-native/fixed Keyboard Shortcuts styling")
    start_panel_source = app_source[
        app_source.find("    def _show_start_panel(self) -> None:"):
        app_source.find("    def _show_document_workspace", app_source.find("    def _show_start_panel(self) -> None:"))
    ]
    if "self.search_container.hide()" in start_panel_source or "self.bottom_search.hide()" in start_panel_source:
        fail("Start a Document must not hide the saved search-bar layout")
    require(start_panel_source, "self._update_find_bar_state()", "disabled Find bar on Start screen")
    require(start_panel_source, "self._update_edit_action_state()", "disabled Edit commands on Start screen")
    require(app_source, "def _update_find_bar_state(self) -> None:", "Find-bar document-state helper")
    require(app_source, "self.search_container.setEnabled(enabled)", "inline Find enabled-state binding")
    require(app_source, "self.bottom_search.setEnabled(enabled)", "split Find enabled-state binding")
    require(app_source, "if not self.document_active:", "no-document Edit-state branch")
    require(app_source, "self.go_to_line_action = self._add_action(", "tracked Go To Line Edit action")
    require(app_source, "self.delete_line_action,", "Delete Line View Only state coverage")
    require(app_source, "def insert_html5_template", "HTML5 template action")
    require(app_source, "def add_custom_tag", "custom tag action")
    require(app_source, "def _show_launch_error", "runtime launch-error handler")
    require(app_source, '"--timbleepad-smoke-test"', "hidden GUI smoke-test switch")
    require(app_source, 'print("GUI smoke test passed.", flush=True)', "GUI smoke-test completion marker")
    require(editor_source, "class HTMLHighlighter", "HTML highlighter")
    require(editor_source, "class CSSHighlighter", "CSS highlighter")
    require(editor_source, "class XMLHighlighter", "XML highlighter")
    require(editor_source, "def _matching_tag_selections", "tag-pair highlighting")
    require(editor_source, "def _try_auto_close_html_tag", "closing-tag completion")
    require(tags_source, 'HTML5_TEMPLATE = """<!doctype html>', "HTML5 template")
    require(tags_source, "COMMON_HTML_TAGS:", "HTML tag catalogue")
    require(tags_source, "TAG_CATEGORIES:", "HTML tag categories")
    for key in ('_tag("abbr"', '_tag("iframe"', '_tag("datalist"', '_tag("search"', '_tag("math"', '_tag("selectedcontent"'):
        require(tags_source, key, "expanded current HTML catalogue")
    for key in ("css:class-rule", "css:responsive-grid", "css:visually-hidden", "xml:doctype", "xml:xsd-schema", "xml:xslt-stylesheet"):
        require(library_source, key, "expanded language-aware Library catalogue")
    require(tag_io_source, 'TAG_COLLECTION_FORMAT = "timblee-pad-tag-collection"', "tag collection format")
    require(tag_io_source, "def parse_tag_collection", "tag collection parser")
    require(tag_io_source, "def build_tag_collection", "tag collection exporter")
    for suffix in ('".html"', '".htm"', '".css"', '".xml"', '".xsd"', '".xsl"', '".xslt"'):
        require(profiles_source, suffix, "document profile suffix")
    require(profiles_source, 'DOCUMENT_TYPE_ORDER = ("html", "css", "xml")', "document type order")
    forbid(profiles_source, '".svg"', "SVG document suffix")
    require(templates_source, 'CURSOR_MARKER = "[[cursor]]"', "template cursor marker")
    require(templates_source, 'or content.count(CURSOR_MARKER) > 1', "persisted template cursor-marker bound")
    require(library_source, 'NON_HTML_LIBRARY_KEYS = frozenset(', "catalogue-derived non-HTML favourite keys")
    require(app_source, 'non_html_favourites = self.favourite_tags & NON_HTML_LIBRARY_KEYS', "catalogue-key favourite classification")
    forbid(app_source, 'if ":" in key', "colon-based favourite classification")
    forbid(app_source, '    HTML5_TEMPLATE,\n', "unused app HTML5_TEMPLATE import")
    forbid(app_source, '    TAG_CATEGORIES,\n', "unused app TAG_CATEGORIES import")
    for template_id in ("html:html5", "css:basic", "xml:basic"):
        require(templates_source, template_id, "built-in template")
    for prefix in ('"css:', '"xml:'):
        require(library_source, prefix, "language-aware Library catalogue")
    for fragment, label in (
        ("class NewDocumentDialog(QDialog)", "New document chooser"),
        ("class DefaultNewDocumentDialog(QDialog)", "default New document chooser"),
        ("class TemplateManagerDialog(QDialog)", "template manager"),
        ('self.file_menu.addMenu("Document Type")', "Document Type menu"),
        ('self.tags_menu = self.app_menu_bar.addMenu("&Library")', "Library application menu"),
        ('http.server.ThreadingHTTPServer(("127.0.0.1", 0)', "loopback preview server"),
        ('url = f"http://127.0.0.1:{port}/', "loopback preview URL"),
        ('self.path_label.setText("No document open")', "explicit no-document status"),
    ):
        require(app_source, fragment, label)

    forbid(app_source, "ET.fromstring", "automatic XML validation")
    forbid(app_source, "_run_document_check", "automatic document checker")

    for fragment in (
        'addMenu("&Run")',
        "Launch in Terminal",
        "Launch as Admin",
        "Force Stop",
        "Make Executable",
        "Remove Executable",
        "class PythonHighlighter",
        "class ShellHighlighter",
    ):
        forbid(app_source + "\n" + editor_source, fragment, "converted application")

    combined_lightweight = (app_source + "\n" + editor_source + "\n" + templates_source + "\n" + library_source).casefold()
    for fragment in ("qwebengineview", "pyqt6.qtwebengine", "subprocess.run([\"node\"", "npm install", "eslint", "prettier"):
        forbid(combined_lightweight, fragment, "lightweight source editor")

    for fragment in (
        "python_command",
        "shell_command",
        "script_terminal_command",
        "sudo_executable",
        "launch_script",
    ):
        forbid(launcher_source, fragment, "host runtime launcher")
    require(launcher_source, 'EDITOR_OVERRIDE_VARIABLE = "TIMBLEEPAD_EDITOR"', "external editor override")
    require(launcher_source, 'parsed.scheme not in {"http", "https"}', "URL scheme guard")
    require(launcher_source, 'if sys.platform == "win32":', "Windows host-opening branch")
    require(launcher_source, 'startfile = getattr(os, "startfile", None)', "Windows native association opening")
    known_editor_index = launcher_source.index('        for executable in (')
    desktop_fallback_index = launcher_source.index('        # Keep the desktop association as a final fallback only.')
    if desktop_fallback_index <= known_editor_index:
        fail("desktop association must remain after known external editors")
    require(app_source, 'details.setOpenExternalLinks(False)', "About direct-link suppression")
    require(app_source, 'details.linkActivated.connect(self._open_about_link)', "About RuntimeLauncher routing")
    require(app_source, 'self.runtime_launcher.open_url(url)', "About URL launcher")
    forbid(app_source, 'details.setOpenExternalLinks(True)', "direct About external-link handling")

    require(paths_source, 'launcher_root / "timblee_pad"', "portable package path")
    require(paths_source, '"sheepypad" / "sheepypad.json"', "one-time Sheepy preference import")

    portable = (PROGRAM_ROOT / "portable/run-timbleepad.sh").read_text(encoding="utf-8")
    require(portable, '"$SCRIPT_DIR/../.."', "portable helper launcher root")

    if (PROGRAM_ROOT / "packaging").exists():
        fail("per-application packaging tree must be absent")
    if (PROGRAM_ROOT / "docs/APPIMAGE_THEMES.md").exists():
        fail("per-application AppImage theme packaging document must be absent")

    root_readme = PROJECT_ROOT / "README.md"
    if not root_readme.is_file():
        fail("root README is missing")
    root_readme_text = root_readme.read_text(encoding="utf-8")
    require(root_readme_text, "Current release: **0.3.3**", "root README current release")
    require(root_readme_text, "Language-aware **Library** with 115 HTML/HTM", "root README HTML Library count")
    require(root_readme_text, "pythoine/pythoine.github.io/main/screenshots/timblee-pad/launcher.png", "root README launcher screenshot")
    require(root_readme_text, "pythoine/pythoine.github.io/main/screenshots/timblee-pad/editor.png", "root README editor screenshot")
    require(root_readme_text, "- Timblee Pad: <https://github.com/pythoine/timblee-pad>", "root README Timblee link")
    require(root_readme_text, "- Issues: <https://github.com/pythoine/timblee-pad/issues>", "root README Issues link")
    require(root_readme_text, "- Suite Pythoine: <https://github.com/pythoine/suite>", "root README Suite link")
    require(root_readme_text, "- Publisher: <https://github.com/brunonlinespace>", "root README Publisher link")

    old_repository = "https://github.com/" + "brunonlinespace/timblee-pad"
    for candidate in [PROJECT_ROOT / "README.md", PROJECT_ROOT / "suite-pythoine-component.json", PROGRAM_ROOT / "app.py", PROGRAM_ROOT / "docs/README.md"]:
        forbid(candidate.read_text(encoding="utf-8"), old_repository, f"old Timblee repository URL in {candidate.name}")

    security_notes = (PROGRAM_ROOT / "docs/SECURITY_AUDIT.md").read_text(encoding="utf-8")
    asset_notes = (PROGRAM_ROOT / "docs/ASSET_NOTES.md").read_text(encoding="utf-8")
    require(security_notes, "# Timblee Pad — security and resilience notes", "version-neutral security notes heading")
    forbid(security_notes.splitlines()[0], "0.1.1-exp", "stale security notes heading")
    require(asset_notes, "The current Timblee Pad source uses the approved", "current asset-notes framing")
    forbid(asset_notes.splitlines()[2] if len(asset_notes.splitlines()) > 2 else asset_notes, "0.1.1-exp1-r1 uses", "stale asset-notes framing")

    for required in (
        PROGRAM_ROOT / "docs/README.md",
        PROGRAM_ROOT / "docs/QA.md",
        PROGRAM_ROOT / "docs/SECURITY_AUDIT.md",
        PROGRAM_ROOT / "docs/RELEASE_NOTES.md",
        PROJECT_ROOT / "LICENSE",
        PROGRAM_ROOT / "requirements.txt",
        PROGRAM_ROOT / "portable/run-timbleepad.sh",
        PROGRAM_ROOT / "qa/tests/test_release_contract.py",
        PROGRAM_ROOT / "qa/tests/test_embedded_tools.py",
        PROGRAM_ROOT / "qa/tests/test_audit_closure.py",
        PROGRAM_ROOT / "qa/tests/test_syntax_lexer.py",
        PROGRAM_ROOT / "qa/tests/test_library_visibility.py",
        PROGRAM_ROOT / "syntax_lexer.py",
    ):
        if not required.is_file():
            fail(f"missing release file: {required.relative_to(PROJECT_ROOT)}")

    for stale in (
        PROJECT_ROOT / "timbleepad",
        PROJECT_ROOT / "packaging",
        PROJECT_ROOT / "portable",
        PROJECT_ROOT / "tests",
        PROJECT_ROOT / "tools",
        PROJECT_ROOT / "README",
        PROJECT_ROOT / "requirements.txt",
    ):
        if stale.exists():
            fail(f"stale top-level path remains: {stale.relative_to(PROJECT_ROOT)}")

    official_master = PROGRAM_ROOT / "assets/icons/timbleepad-master.png"
    official_master_sha256 = "ae82645ac519af475e1533d07dcdb40666e620e3247ac5ef260034285d9c1be1"
    if hashlib.sha256(official_master.read_bytes()).hexdigest() != official_master_sha256:
        fail("Official Timblee Pad master icon is not the approved 0.1.0-r2 asset")
    source_svg = PROGRAM_ROOT / "assets/icons/timbleepad.svg"
    if not source_svg.is_file():
        fail("approved Timblee source SVG wrapper is missing")

    if not MANIFEST.is_file():
        fail("timblee_pad/SOURCE_MANIFEST.sha256 is missing")
    manifest: dict[str, str] = {}
    for raw_line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not raw_line.strip():
            continue
        try:
            digest, relative = raw_line.split("  ", 1)
        except ValueError:
            fail("malformed SOURCE_MANIFEST.sha256 entry")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            fail(f"invalid SOURCE_MANIFEST.sha256 digest: {digest!r}")
        candidate = Path(relative)
        if (
            not relative
            or relative.startswith("./")
            or relative.startswith("/")
            or "\\" in relative
            or candidate.is_absolute()
            or ".." in candidate.parts
            or candidate.as_posix() != relative
        ):
            fail(f"unsafe or ambiguous source-manifest path: {relative!r}")
        if relative in manifest:
            fail(f"duplicate source-manifest path: {relative}")
        manifest[relative] = digest

    actual_files = manifest_files()
    actual_names = {path.relative_to(PROJECT_ROOT).as_posix() for path in actual_files}
    if set(manifest) != actual_names:
        missing = sorted(actual_names - set(manifest))
        extra = sorted(set(manifest) - actual_names)
        fail(f"source manifest file list mismatch; missing={missing[:1]} extra={extra[:1]}")
    for path in actual_files:
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if manifest.get(relative) != digest:
            fail(f"source manifest digest mismatch: {relative}")

    print("Timblee Pad 0.3.3 static release checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
