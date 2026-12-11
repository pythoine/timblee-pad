# Timblee Pad 0.3.0 — housekeeping promotion audit

## Baseline and scope

0.3.0 is based only on canonical Timblee Pad 0.2.9 plus the explicitly requested unissued housekeeping changes. The 0.2.9 Universal Technical Standards corrective remains the technical baseline.

## Promoted housekeeping changes

1. **Keyboard Shortcuts dialog:** live QAction-derived inventory, resizable 700×560 native dialog, search/category filtering, alternating rows, and token-based shortcut fuzziness.
2. **About terminology:** `Preferences:` is relabelled `Configuration:` only.
3. **Default New Document layout:** native QFormLayout fields expand coherently; no stylesheet or fixed-width workaround is introduced.
4. **Documentation target:** Help → Documentation / F1 opens the public source-root `README.md`, not `timblee_pad/docs/README.md`.

## Preserved contracts

- Universal source-manifest canonical-path validation remains intact.
- Stable desktop/AppStream identities remain `timbleepad` / `io.github.brunonlinespace.timbleepad`.
- No factory-provided QSS/theme dependency is reintroduced.
- No per-application AppImage/Windows packaging tree is reintroduced.
- Root public README content changes only for the release version reference.

## Source validation executed

- Retained unit/regression suite: **74/74 passed** before packaging.
- Static release gate: passed before packaging.
- `python -S main.py --version`: `Timblee Pad 0.3.0`, exit zero.
- `bash -n timblee_pad/portable/run-timbleepad.sh`: passed.
- Root `main.py` and portable launcher retain executable mode `0755`.

Fresh-archive validation is required before issue. Native GUI/factory execution is not claimed when PyQt6/the factory environment is unavailable.
