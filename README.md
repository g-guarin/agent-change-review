# agent-change-review

Review of a change that an AI agent made to research software: a verifiable record, tests written by someone else, and a person's signed decision.

Author: Giovany Guarín Ramírez. Version 0.2.8, draft. [En español](README.es.md)

This is a working prototype. It has been tried with simulated data only; it has not measured real agents and it does not show that a program is correct. A program written to deceive can pass this review, because the code under review can read the case file. It is not a security barrier.

## See it work

Python 3.10 or later and OpenSSL 3 (it comes with Git for Windows and with most Linux systems). No network, nothing to install. The pages it writes come as Markdown, plain text and PDF.

```
python research-change-review/DEMO.py --en
```

## What is here

| Folder | What it is |
|---|---|
| `agent-step-record` | Compares the record an agent kept of its steps with rules and with the files. |
| `signed-lineage` | A chained record, a person's signed decision over it, and a separate verifier. |
| `independent-change-check` | Checks a change with tests written by someone other than its author. |
| `research-change-review` | Joins the three and writes one page for whoever decides. It carries a copy of them. |
| `01_ENSAYO_DEL_PILOTO` | Rehearsal of the pilot with simulated errors (notes in Spanish). |
| `02_COMPARADOR` | Compares four ways of reviewing and says whether the criterion written beforehand is met (notes in Spanish). |

Each package has its own README, with its limits, and its own version.

## Tests

In each package: `python -m unittest discover -s tests`. In `02_COMPARADOR`: `python -m unittest`.

## License

Code and the four packages, with their documentation: Apache-2.0 (`LICENSE`). Other documents, and the data of `01_ENSAYO_DEL_PILOTO`: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Detail in `NOTICE`.
