# agent-step-record

Checks the steps an AI agent recorded against rules written by a person, and against the files that really changed.

Author: Giovany Guarín Ramírez. Apache-2.0. Version 0.2.2, draft. [En español](README.es.md)

## What it does

- Reads the agent's record (what it did, with which tool, on which file, and why) and a policy the agent did not write.
- Answers `IN_RULES`, `OUT_OF_RULES` or `CANNOT_TELL`, with the reasons.
- Compares two snapshots of the folder, taken by the reviewer, so a change the agent did not record shows up.
- Only the tools listed in `writes` may change files, and only those also listed in `deletes` may delete them. Without `deletes`, none may. Deleted files are always listed.
- Of a `.git` folder it skips only the files that Git rewrites as it works (index, objects, branches, logs, messages). Settings, hooks and their examples, and any other file there count.
- The agent cannot grade itself: a record that says «this was allowed» is not read.

## Use

```
agent-step-record snapshot project before.json      (before the agent works)
agent-step-record snapshot project after.json       (afterwards)
agent-step-record check record.json policy.json --before before.json --after after.json
```

Exit code: 0 in the rules, 1 out of them, 3 cannot tell, 4 not done. The files in `examples/` can be run as they are.

## What it does not do

- It does not stop the agent: it reviews afterwards.
- It does not see what the agent read or sent elsewhere, nor a file changed and put back, nor empty folders, permissions or the hidden streams of Windows files.
- A tool in `writes` may also create files where it is allowed.
- Something hidden in `.git` under the name of an object, a branch, a log or a message is not seen.
- Emptying a file, or removing tests from inside it, is an edit, not a deletion.
- Without snapshots it never answers `IN_RULES`.
- A test run leaves `__pycache__` folders; they count as unrecorded changes. Set `PYTHONDONTWRITEBYTECODE=1`.

## Tests

```
python -m unittest discover -s tests
```
