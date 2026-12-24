# Timblee Pad 0.3.3 — Library visibility and shortcut corrective

## Lineage

- Exact parent: Timblee-Pad-0.3.2-source.zip
- Parent SHA-256: 82c71cdd2096493c2e0f6f63fd040968663ec2f64327916944b958bfa1935a44
- Reference: user-supplied Sheepy-Pad-0.5.4-source(1).zip
- Reference SHA-256: 5435ed7d88828a8c4db28e58f18e53ca688286a795e8617c43b25a8a8ec8b333

## Scoped corrective

The parent stored placement but not the user's visibility choice. The
corrective adds two validated preferences:
`tag_library_sidebar_hidden` (boolean, default false) and
`tag_library_cycle_next_sidebar` (left/right, default left).
F9 and the close button save visibility immediately through the existing
atomic store. Explicit placement changes show the configured sidebar.
Older settings without the new keys preserve previous defaults.

F9 replaces Ctrl+L. Shift+F9 cycles Left → Floating → Right → Floating → Left.
The floating modeless dialog reuses the same menu QAction objects for both
keys. Cycle phase survives relaunch. The active-document guard is retained;
the Start screen never shows an embedded sidebar.

Unrelated sequential saves from stale windows preserve the three Library
keys currently on disk, including when an older window closes. This is
not a replacement of the overall preferences store or a cross-process
locking guarantee for simultaneous writes. Save errors on explicit Library
changes are reported in the status bar.

## Validation

Seven new offscreen real Qt tests cover real key events and the close
button, saved visibility on direct-file/default-document launch, no-document
state, four-step cycle from the floating dialog, phase persistence, legacy
configuration defaults, explicit placement, shortcut inventory/menu-only
mode, and stale-window saves. The retained 104 tests include the complete
0.3.2 semantic syntax regression suite.

Root README edits are limited to the authorised version, Library
visibility/cycle descriptions, shortcut table, and preference description.
All other root README content is unchanged. No other runtime behaviour,
syntax lexer or theme implementation was altered. The existing metadata and
source-only distribution contract are retained.

Native desktop testing on the user's system and external factory
compilation are not claimed.
