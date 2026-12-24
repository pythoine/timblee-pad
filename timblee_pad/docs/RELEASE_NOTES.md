# Timblee Pad 0.3.3

Based on issued Timblee Pad 0.3.2. Library behaviour ported from the supplied
Sheepy Pad 0.5.4 source.

- Persist embedded sidebar visibility separately from placement. F9 and ×
  remember the choice across relaunches; explicit View placement shows the
  selected sidebar.
- F9 replaces Ctrl+L. Shift+F9 cycles Left Sidebar → Floating → Right Sidebar
  → Floating → Left Sidebar. Both bindings use the same QAction objects in
  the floating dialog; the next sidebar survives relaunch.
- Start a Document remains sidebar-free; Library shortcuts retain the
  existing active-document requirement.
- Preserve the most recently saved sidebar preferences during unrelated
  sequential saves from older windows.
- Preserve the 0.3.2 syntax lexer, editor palettes, UI geometry, all other
  shortcuts, identity and source-only packaging.
- Public README changes confined to the authorised version, Library
  visibility/cycle descriptions, shortcut table and preferences sentence.
