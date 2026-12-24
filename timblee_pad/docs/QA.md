# Timblee Pad 0.3.3 QA

Run automated QA first:

```bash
timblee_pad/qa/run-qa.sh
```

## GUI smoke tests

1. File-less Always Ask launch: confirm **Start a Document** appears in the normal workspace. In all four saved layouts, Find remains visible in the configured location but disabled; Edit commands remain visible but disabled.
2. Create/open a document and confirm Find/Edit enable without moving. Verify View Only still leaves Copy, Select All and Go To Line available while mutating commands are disabled.
3. Create/open HTML, CSS and XML-family files and confirm extension-driven type, highlighting, templates and Library content. `.svg` must be rejected as unsupported.
4. Confirm the toolbar contains File/Edit/View/Library/Help and Preview but no permanent document-type shortcut. **File → Document Type** remains available for active documents.
5. Confirm the status bar has no Type OK, Looks like…, XML check, or other document-validation indicator.
6. Open **View → Library → Left Sidebar** and **Right Sidebar**. Confirm the sidebar uses a catalogue drop-down plus × and does **not** show Add Custom/Remove Custom/Import/Export button rows. The floating Library remains tabbed and retains those controls.
7. With no favourites for the active document type, confirm **Favourites** is absent from the sidebar selector, floating Library tabs and Library menu and that **All** is selected. Add one favourite and confirm Favourites appears; remove the last favourite while Favourites is selected and confirm the Library falls back to All.
8. With Left/Right Sidebar selected, use **F9** and the × button to hide/show the sidebar without changing the checked View preference. Relaunch after both hidden and shown choices; the saved state must be restored when a document becomes active. With **Floating Only** selected, F9 must open/close the floating Library. **Shift+F9** must cycle Left → Floating → Right → Floating → Left even from the focused floating dialog. Relaunch in either Floating phase and verify the next sidebar is correct. Ctrl+L must no longer toggle the Library.
9. Confirm Library insertion shortcuts are **Ctrl+1 … Ctrl+0**, no active Ctrl+Alt shortcut remains, and the Keyboard Shortcuts dialog displays literal `<html>`, `<head>`, `<img>` labels instead of blank rows/images.
10. Confirm file mappings: External Editor Ctrl+Shift+E, Rename F2, Duplicate File Ctrl+Shift+D, Open Containing Folder Ctrl+Shift+O, and Delete File has no shortcut.
11. Verify Library breadth and insertion for HTML/CSS/XML, including representative new HTML elements, CSS patterns/at-rules and XML/XSD/XSLT entries.
12. For **Split — Toolbar Up / Search Down**, verify a left/right Library sidebar spans the workspace height and the Find bar sits only under the editor column.
13. For **Split — Toolbar Down / Search Top**, verify the Find bar sits only above the editor column and the sidebar spans down to the bottom toolbar.
14. Re-test Inline Top/Bottom: Find stays inline in the toolbar and sidebar placement remains unchanged.
15. Toggle **Dark Editor** off/on and verify matching light/dark syntax palettes.
16. Preview saved HTML and XML through localhost; CSS Preview remains disabled.
17. Re-test templates, favourites, HTML custom tags/import/export, drag/drop modes and safe save/external-change prompts.

## Syntax highlighting acceptance

The semantic suite checks both required colours and required absence of colours,
disjoint and legal token spans, mixed-language boundaries, tag pairs, escaped
and multiline regions, and deterministic malformed-input samples. Run with
PyQt6 available and `QT_QPA_PLATFORM=offscreen` for actual format ranges,
both colour schemes, UTF-16 offsets, language switching and rehighlighting
after edits. A skipped Qt suite is not evidence that Qt behaviour passed.

Manually verify representative HTML, CSS and XML files in native desktop
sessions, including typing/deleting quote and comment delimiters and moving
the cursor over tags, then confirm save/undo behaviour and appearance.

## Release contract

- `python main.py --version` → `Timblee Pad 0.3.3`.
- Portable source root contains `README.md`, `main.py`, `suite-pythoine-component.json` and `timblee_pad/`.
- `suite-pythoine-component.json` routing matches the HTML/CSS/XML-family document profiles.
- No per-application AppImage or Windows packaging directory is present.

## Inherited Universal Technical Standards checks

- `SOURCE_MANIFEST.sha256` must use canonical source-root-relative POSIX paths and complete tree coverage.
- `desktop_id` is `timbleepad`; `appstream_id` is `io.github.brunonlinespace.timbleepad`.
- App runtime must contain no factory-provided Breeze QSS lookup, `TIMBLEEPAD_APPIMAGE_THEME`, or `--appimage-theme` dependency.
- `python -S main.py --version` from outside the source root must print exactly `Timblee Pad 0.3.3`.
