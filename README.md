# agent-change-review

[![Tests](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml/badge.svg)](https://github.com/g-guarin/agent-change-review/actions/workflows/tests.yml)
![License](https://img.shields.io/badge/license-Apache%202.0-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25783280.svg)](https://doi.org/10.5281/zenodo.25783280)

**Independent, verifiable review of changes made by AI agents to research software.**

**Author:** Giovany Guarín Ramírez · **Version:** 0.3.0 (working prototype) · [En español](README.es.md)

When an AI coding agent modifies research software and writes its own tests, subtle numerical or behavioral errors can pass without raising exceptions. `agent-change-review` separates code generation from verification in three auditable layers using only the Python standard library (Python 3.10+) and OpenSSL 3:

1. **Record vs. real files (`agent-step-record`):** checks what the agent logged against human-written rules and independent before/after snapshots of the repository.
2. **Independent behavioral checks (`independent-change-check`):** runs test cases written without seeing the change, verifying both fixes and preservation of previously healthy behavior. For changes that must not alter results, it can also compare the code before and after on generated inputs.
3. **Chained evidence and signed human decision (`signed-lineage` + `research-change-review`):** binds all checks into a hash-chained record, generates a single review sheet (Markdown, plain text, and PDF) marking every item as *measured*, *derived*, or *declared*, and records a person's Ed25519 signature over the complete review.

## What is verified today

- **Automated test suites:** 107 unit tests across the four packages and 14 comparator tests pass on **Linux** (Python 3.10 to 3.14) and **Windows** (Python 3.14); the 12 two-model trial tests, in their fixed version, pass on Windows. GitHub repeats everything on Linux and Windows with each change: 24 jobs, with the result in the badge above. Details: [test report](docs/TEST_REPORT_0.3.0.md).
- **Offline end-to-end demonstration and pilot bench:** a single-command offline demo (`DEMO.py`), a 10-fault statistical rehearsal bench (`01_ENSAYO_DEL_PILOTO`) with independent SciPy/statsmodels reference values, and a four-way comparator (`02_COMPARADOR`).
- **Trial of the system with two real models** (30 December 2026, 64 of 64 replies): with cases from models that had not seen the code, it detected 14 of 16 faulty changes with a model from Anthropic and 16 of 16 with one from DeepSeek, and stopped none of the 32 correct ones. The minimum fixed beforehand was detecting 90% in both, so the reading is **"met in one model"**. These are eight short calculations, not agents in real projects. Full results, with two earlier trials: `03_PRUEBA_CON_DOS_MODELOS/RESULTADOS_ANTERIORES.md` (in Spanish).
- **Trial on real statistical packages:** in a Linux trial, `independent-change-check` executed and caught planted faults on four real functions from `Pingouin 0.7.0` and `statsmodels 0.15.0` (including missing-value handling via adapter).
- **Shared infrastructure with [MODEC-CE](https://github.com/g-guarin/modec-ce):** the optional `research_change_review.consult` module reuses the Anthropic and DeepSeek provider clients, hard spending caps, and verifiable evidence conventions of `MODEC-CE v0.4.2` (Apache-2.0, [doi.org/10.5281/zenodo.24458219](https://doi.org/10.5281/zenodo.24458219)), which has published real-provider runs across both live APIs (three 48-call runs, 144 live queries total), adding explicit guards against empty, truncated, or mismatched-model responses.

## See it work

Requires Python 3.10+ and OpenSSL 3 (included with Git for Windows and most Linux distributions). No network access and no package installation required:

```bash
python research-change-review/DEMO.py --en
```

The review sheet is generated in Markdown, plain text, and PDF.

## Repository structure

| Folder | Role |
|---|---|
| `agent-step-record` | Compares an agent's recorded steps against rules and external before/after file snapshots. |
| `signed-lineage` | Hash-chained audit record, password-protected Ed25519 human decision signing, and separate verifier. |
| `independent-change-check` | Tests a code change with cases written independently of the change author. |
| `research-change-review` | Integrates the three packages, writes the one-page review sheet, and includes optional budgeted provider calls (`consult.py`). |
| `01_ENSAYO_DEL_PILOTO` | Pilot rehearsal bench with 10 simulated statistical and conduct faults (notes in Spanish). |
| `02_COMPARADOR` | Compares four review methods against a pre-registered success criterion (notes in Spanish). |
| `03_PRUEBA_CON_DOS_MODELOS` | Asks two models from different providers for test cases and measures what the system detects with them, under rules fixed beforehand (notes in Spanish). |
| `docs/TEST_REPORT_0.3.0.md` | Results on Linux, on Windows and with two real models. |
| `docs/ADVERSARIAL_CHECKS_SUMMARY.md` | Summary of internal pre-release adversarial test rounds and closed vulnerabilities. |

Each package includes its own `README.md`, `CHANGELOG.md`, tests, and declared limits.

## Running tests

In each package folder (`agent-step-record`, `signed-lineage`, `independent-change-check`, `research-change-review`):

```bash
python -m unittest discover -s tests
```

In `02_COMPARADOR` and `03_PRUEBA_CON_DOS_MODELOS`:

```bash
python -m unittest
```

## Current scope and known limits

- **Pre-pilot validation:** while the provider clients shared with `MODEC-CE` have published live runs against two real APIs, `agent-change-review` itself has so far been evaluated on unit tests, simulated rehearsal runs, a four-function Linux package trial, and test cases written by two real models for short calculations—not yet on live coding agents. Measuring real agent changes is the purpose of the planned comparative pilot.
- **Verdict semantics:** `NOT_REFUTED` means no independent case failed; it never proves a program is correct. Cryptographic signatures identify which key approved or rejected a review, not that declared statements are true.
- **Open isolation limit (Milestone 1):** code under test currently executes with the same OS permissions as the tool, so a deliberately deceptive program could read the expected-answer file if accessible on disk (reproduced on Linux and Windows and declared on every sheet). Process-level read isolation using Linux Landlock has already succeeded on a test copy; completing OS-level isolation for Linux and Windows—with fail-closed `CANNOT_TELL` fallback wherever isolation cannot be verified—is scheduled as the first milestone.
- **Security review status:** internal pre-release adversarial rounds closed 20 of 27 successful break attempts in the first round and 8 serious holes in follow-up rounds (`docs/ADVERSARIAL_CHECKS_SUMMARY.md`), but no independent external security audit has been performed yet.

## License

Code: **Apache-2.0** (`LICENSE`, `NOTICE`). Documentation and benchmark data: **[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**.
