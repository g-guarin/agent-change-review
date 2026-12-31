# Changelog

## 0.3.0

- Part updated to 0.3.0 (`independent-change-check`). The sheet says on how many inputs the code was compared with the one before the change, and how many cases were removed.
- `consult.ask` can ask again when the provider is busy (`tries`), and says what the provider answered (`status`).

## 0.2.8 (first public version)

- Part updated to 0.2.8 (`independent-change-check`, which starts no extra process when there is no `__pycache__`).

## 0.2.7 (not released)

- New stated limit: the code under test could read the file of cases and copy the expected answers. How things are checked does not change.

## 0.2.6 (not released)

- `review` and `close` can also write their page as plain text and as PDF (`--copies`), without any other package. An altered copy of the sheet makes the review invalid.
- The option that installed MODEC-CE by name was removed: that name is not registered in the public index of Python packages.

## 0.2.5 (not released)

- The demonstration shows which OpenSSL is used, and `decide` warns on Windows if it should be updated (`signed-lineage` 0.2.5).

## 0.2.4 (not released)

- Part updated to 0.2.4 (`independent-change-check`).

## 0.2.3 (not released)

- Part updated to 0.2.3 (`independent-change-check`).

## 0.2.2 (not released)

- Each part of the sheet says whether it is measured, derived or declared.
- The name of a file of the context cannot turn the text of the sheet around.
- Parts updated to 0.2.2 (`agent-step-record`, `independent-change-check`).

## 0.2.1 (not released)

- An empty file no longer counts as backing for the context, nor does invisible text as an answer.
- A `context.json` added after the review makes it invalid.
- Parts updated to 0.2.1 (`agent-step-record`, `independent-change-check`).

## 0.2.0 (not released)

- Optional context: model, version, instructions, assumptions, constraints and what was discarded, each with the file that backs it or marked as missing.
- The sheet lists the deleted files and says when an adapter was used.
- Parts updated to 0.2.0 (`agent-step-record`, `independent-change-check`).

## 0.1.0 (not released)

- First version.
