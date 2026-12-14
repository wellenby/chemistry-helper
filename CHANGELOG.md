# Changes

## 1.1.0 · 2026-12-14

- Sample steep sections of pH curves more closely and preserve exact sample volumes in CSV exports.
- Reject oversized input and numeric values that would silently round onto accepted boundaries.
- Retry difficult equilibrium calculations with a smaller step. Mark solver warnings in the result, details and CSV.
- Release widgets when search and selection dialogs close. Keep pending file writes alive during shutdown.
- Follow the session language on first launch. Migrate valid local settings from 1.0.x without deleting the original files.
- Protect preferences, favorites and launcher updates against conflicting edits and incomplete writes.
- Add an offline source build, desktop integration, AppStream metadata and Linux CI checks.

## 1.0.1 · 2026-12-13

- Account for address space already reserved by debuggers in the isolated worker.
- Provide a VS Code launch profile for the main application.

## 1.0.0 · 2026-12-13

- Introduce the IPhreeqc model, temperature controls, animated mixing, bilingual search and CSV export.
