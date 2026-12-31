# Changelog

## 0.3.0

- `independent-change-check` 0.3.0: optional comparison with the code before the change (`unchanged`) and validation of expected values against an independent reference (`validate`).
- `research-change-review` 0.3.0: the sheet shows both; `consult.ask` can ask again when the provider is busy.
- New `03_PRUEBA_CON_DOS_MODELOS`: asks two models from different providers for test cases and measures whether they copy a mistake they can see, and what the system detects with their cases. Includes its first complete run (64 of 64 replies; reading: met in one model), an attempt stopped by a rejected key, and the results of two earlier trials.
- New `docs/TEST_REPORT_0.3.0.md`: results on Linux, on Windows and with two real models.
- `agent-step-record` and `signed-lineage` do not change.

## 0.2.8 (first public version)

- `independent-change-check` 0.2.8: skips spawning `_cached.py` when no `__pycache__` directory is present in the folder under test; there is nothing to compare in that case, so results do not change. On one Windows computer, three calls of `check()` went from 38.7 s to 23.7 s in total. README version synchronized.
- `research-change-review` 0.2.8: embedded `_parts/` synced via `tools/sync_parts.py` with updated `PARTS.json` fingerprints.
- Added `NOTICE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `.gitattributes`, `.github/PULL_REQUEST_TEMPLATE.md`, root `CHANGELOG.md`, expanded `CITATION.cff`, and `docs/ADVERSARIAL_CHECKS_SUMMARY.md`.
- `NOTICE` and the root README state which files each licence covers.
- Zenodo archive: concept DOI `10.5281/zenodo.25783280` (all versions); version `v0.2.8` DOI `10.5281/zenodo.25783281`.

## 0.2.7 (not released)

- Declared known open limit (code under review can read expected answers when running with the same OS permissions) across root README, `independent-change-check`, and `research-change-review` sheets.
