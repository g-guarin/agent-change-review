# Internal Adversarial Testing Summary (Pre-release)

Author: Giovany Guarín Ramírez.  
Status: Internal pre-release self-testing summary (not an external security audit).

Before public release, the four packages (`agent-step-record`, `signed-lineage`, `independent-change-check`, `research-change-review`) underwent internal adversarial testing by an AI agent that had taken no part in the first version, followed by iterative cross-checks across versions `0.1.0` through `0.2.8`.

## Summary of rounds

| Round / Version | Scope | Outcome | Where reflected in code |
|---|---|---|---|
| Initial round (`0.1.0` -> `0.2.0`) | 51 break attempts against the 4 packages | 27 succeeded; 20 closed (including forged review before signing, read-only tool writing files, stale bytecode / shadowing, deleting files disguised as edits); 7 non-high limits remain declared | Package `README.md` limitation sections and `CHANGELOG.md` |
| Follow-up round 1 (`0.2.0` -> `0.2.1`) | Cross-check on copies, adapters, and `.git` handling | 3 serious holes closed: good copy masking damaged `src/` module, change supplying its own `case_adapter`, hiding code in `.git` / case-insensitive `HOOKS` | `agent-step-record` 0.2.1, `independent-change-check` 0.2.1 |
| Follow-up round 2 (`0.2.1` -> `0.2.2`) | Module shadowing, orphan `.pyc`, `src/` moves | 2 serious holes closed: file shadowing stdlib/installed module (e.g., `statistics.py`), orphan `.pyc` without source (plus `src/` move check and Unicode author normalization) | `independent-change-check` 0.2.2 |
| Follow-up round 3 (`0.2.2` -> `0.2.3`) | Windows `.pyw` imports and unchecked `.pyc` flags | 2 serious holes closed: Windows `.pyw` shadowing (`statistics.pyw`), `__pycache__` `.pyc` flagged to skip source comparison | `independent-change-check` 0.2.3 |
| Follow-up round 4 (`0.2.3` -> `0.2.4`) | Timestamp / checked-hash `.pyc` tampering | 1 serious hole closed: `__pycache__` `.pyc` bytecode mismatching its source (`_cached.py`) | `independent-change-check` 0.2.4 |
| Latest check (`0.2.6` -> `0.2.7`) | Same-user filesystem access by reviewed code | **1 known hole still open:** code under test runs with the tool's OS permissions and can read `cases.json` if accessible. Reproduced on Linux and Windows; Linux Landlock fix prototyped on a copy; Windows needs a different mechanism, not yet tried | Root `README.md`, `independent-change-check/check.py` (`limits`), `research-change-review/sheet.py` |

## Limitations explicitly kept open

- No independent external security audit has been performed yet.
- Code that detects test execution and behaves honestly only during testing can still pass.
- Empty directories, file permissions, and Windows Alternate Data Streams are not tracked by `agent-step-record`.
- Removing a signed rejection entry without an external copy/anchor is not detectable from the local file alone.
