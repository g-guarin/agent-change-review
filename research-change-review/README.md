# research-change-review

Reviews a change an AI agent made to research software: verifiable record, tests by someone else, and a person's signed decision.

Author: Giovany Guarín Ramírez. Apache-2.0. Version 0.2.8, draft. [En español](README.es.md)

## See it work

Double-click `DEMO.py` (Python 3.10 or later and OpenSSL 3; no network). For English: `python DEMO.py --en`.

On Windows it warns if the OpenSSL in use is older than the reference of its branch (3.5.10, 4.0.4 or 4.1.1, published on 2026-12-01) or if its branch is not among them: update it before signing. On Linux it shows the version and does not compare it, because distributions fix faults without changing the number. It is only a warning: it blocks nothing, changes no result and uses no network.

A simulated agent «simplifies» Cohen's d. Its own tests pass, because both groups always have the same size. The cases written by someone else, with groups of different size, find that the result changed. You decide, the decision is signed, and an altered copy of the record is noticed.

## What it does

1. Checks the agent's record against the rules and the files (`agent-step-record`).
2. Checks the change with tests written by someone else (`independent-change-check`).
3. Chains both answers, and a person signs over them (`signed-lineage`).
4. Shows how the change came about, if it was recorded: model, version, instructions, assumptions, constraints and what was discarded. Each answer names the file that backs it, or is shown as missing. There is no score.
5. Writes one page for whoever decides, in English or Spanish. Each part says whether it was measured by the tool, derived from that, or declared by someone.
6. With `--copies`, `review` and `close` also write that page as plain text and as PDF. The page in Markdown is the one that counts; if a copy of the sheet is altered, it is noticed. The PDF uses the standard Latin fonts: any other letter is shown with its number, for example [U+03B1].

`review` prints the fingerprint of the review: write it down outside the folder. Before signing, `decide` checks that fingerprint, checks that the sheet says what the chain says, and runs the tests again, so nobody can prepare a false review for the person to sign. `close` verifies everything again, including that the code is still the one reviewed, and writes `RESULT.md`.

## Use

```
research-change-review new-key ana.key ana.pub
research-change-review rules rules.json --person ana "Ana" ana.pub
research-change-review review REVIEW --before before --after after --record record.json --policy policy.json --cases cases.json --rules rules.json
research-change-review decide REVIEW --person ana --key ana.key --decision reject --reason "..." --head <fingerprint of the review> --before before --after after
research-change-review close REVIEW --rules-fingerprint <fingerprint> --before before --after after
```

To record how the change came about, add `--context context.json --evidence folder` to `review`, and the same `--evidence` to `decide`. The files are named and fingerprinted, not copied: they may hold private text. Example of `context.json`:

```json
{"model": {"says": "name of the model", "evidence": null},
 "instructions": {"says": "simplify without changing results", "evidence": "instructions.txt"},
 "discarded": null}
```

`consult.py` (optional) asks one question to a model through [MODEC-CE](https://github.com/g-guarin/modec-ce), and keeps the whole answer. It uses MODEC-CE `v0.4.2` from the cloned folder, not installed as a package. MODEC-CE is not in the public index of Python packages: do not install by name one that appears there. An answer that is empty, cut, from another model or without its consumption does not count.

## What it does not do

- It does not check that the context is true: a file shows that it was kept.
- It recommends; a person decides, and can go against the recommendation.
- It does not show that a program is correct.
- It has not been measured with real agents or on real research software. The example is simulated.
- The limits of its three parts apply. They are copied, unchanged, in `src/research_change_review/_parts`.

## Tests

```
python -m unittest discover -s tests
```
