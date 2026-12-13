# Timblee Pad 0.3.1 — About corrective audit

## Baseline and scope

0.3.1 is based directly on canonical Timblee Pad 0.3.0. The functional scope is limited to two About-dialog corrections plus normal version/release QA bookkeeping.

## Corrective changes

1. **Tribute wording:** `to the work.` becomes `to the world.`.
2. **Sheepy Pad attribution:** only the words `Sheepy Pad` in the About framework attribution are linked to `https://github.com/pythoine/sheepy-pad`.

## Preserved contracts

- All 0.3.0 editor/runtime behaviour remains unchanged outside the About text/link.
- Universal source-manifest canonical-path validation remains intact.
- Stable desktop/AppStream identities remain `timbleepad` / `io.github.brunonlinespace.timbleepad`.
- No factory-provided QSS/theme dependency is reintroduced.
- No per-application AppImage/Windows packaging tree is reintroduced.
- Root public README changes only for the release version reference.

## Validation requirement

The full retained unit/regression suite, static release gate, dependency-free version probe, canonical manifest check, archive cleanliness scan, and fresh-extraction rerun must pass before issue. Native GUI execution is not claimed when PyQt6 is unavailable.
