# signed-lineage

A chained record, a person's signed decision over the whole of it, and a separate verifier.

Author: Giovany Guarín Ramírez. Apache-2.0. Version 0.2.5, draft. [En español](README.es.md)

## What it does

- Each entry carries the fingerprint of the one before it.
- A person signs `accept` or `reject`, with a reason, over the whole record. Their key is protected by a password, so an agent working in the same account cannot sign with the file alone.
- The verifier answers `ACCEPTED`, `REJECTED`, `INCOMPLETE`, `INVALID` or `CANNOT_TELL`. A required step that never happened is `INCOMPLETE`, never accepted.

## Use

```
signed-lineage new-key ana.key ana.pub
signed-lineage rules-fingerprint rules.json         (send it to the verifier by another way)
signed-lineage start rules.json chain.jsonl
signed-lineage add chain.jsonl change change.json
signed-lineage decide rules.json chain.jsonl decisions.jsonl --person ana --decision accept --reason "..." --key ana.key
signed-lineage verify rules.json chain.jsonl decisions.jsonl --rules-fingerprint <fingerprint>
```

`python examples/walkthrough.py` does all of it with a throwaway key.

It needs OpenSSL 3 (it comes with Git for Windows and with most Linux systems). No Python package is needed, and no cryptography is written here.

On Windows it warns if the OpenSSL in use is older than the reference of its branch (3.5.10, 4.0.4 or 4.1.1, published on 2026-12-01) or if its branch is not among them: update it before signing. On Linux it shows the version and does not compare it, because distributions fix faults without changing the number. It is only a warning: it blocks nothing, changes no result and uses no network.

## What it does not do

- It lets an alteration be noticed; it does not prevent it.
- Someone who rebuilds the whole chain is noticed only by a signature or by an anchor kept elsewhere (`signed-lineage anchor`).
- If someone removes a signed rejection from the file, this is not noticed. Keep a copy of the decisions somewhere else.
- A signature shows which key decided. It does not show that what was recorded is true, or that the key was not lent or stolen.
- Times are declared by whoever writes; there is no independent time-stamp.
- It has not had an external security review.

## Tests

```
python -m unittest discover -s tests
```
