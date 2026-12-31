# independent-change-check

Tries to refute a code change with tests written by someone else, and looks at whether it broke what worked.

Author: Giovany Guarín Ramírez. Apache-2.0. Version 0.3.0, draft. [En español](README.es.md)

## What it does

- Receives the code before and after the change, and a file of cases: input, expected result and who wrote them.
- Runs every case twice, in a separate process and on a copy.
- Answers `NOT_REFUTED`, `REFUTED` (with the case, so that anyone can repeat it) or `CANNOT_TELL`.
- Finds the code in the folder itself or in an inner `src/`. If it is in both, or the change moves it from one to the other, it cannot tell.
- It cannot tell either when the change brings a file that takes the place of a library (its own `statistics.py` or `pandas/`), or compiled code that Python uses without looking at its source or that does not say the same as its source.
- It cannot tell when the cases were written by the author of the change or by someone who saw it, when there are no healthy cases, when a case was not healthy before, when the answers vary, or when the code is too slow.

## Use

```
independent-change-check examples/before examples/after examples/cases.json
```

### Functions that receive or return tables

A table returned by pandas is compared as `{column: [values]}`. When a function receives a table, or returns another kind of object, the author of the cases adds an adapter to `cases.json`: a small program that builds the table and turns the answer into simple data. It is kept outside the project, and it must run some function of the project; if it does not, the answer is `CANNOT_TELL`.

```
independent-change-check examples/table/before examples/table/after examples/table/cases.json      (needs pandas)
```

If the code under test needs environment variables, name them in `INDEPENDENT_CHANGE_CHECK_KEEP_ENV`; the rest are not passed on.

### When the change must not alter results

Good cases can miss a mistake, or be spoiled if whoever wrote them saw the code. If the task was to simplify, reorganise or speed up, the author of the cases can also describe what the function receives:

```
"unchanged": {"why": "the task was to simplify", "arguments": {"a": {"kind": "numbers"}, "b": {"kind": "numbers"}}}
```

The tool makes 200 inputs from that description and compares the code before and after. A difference gives `REFUTED`, with the input that shows it. If the code before the change answers fewer than 50, the answer is `CANNOT_TELL`. The kinds are `numbers`, `probabilities`, `categories` and `table`; `min_length`, `missing` and `same_length` are explained in `unchanged.py`. Do not use it when the change was meant to alter results.

### Cases with a wrong expected value

`validate(cases, folder, "module:function")` compares each expected value with an independent reference and moves those that do not match to `excluded`. The number removed appears in the result and on the sheet. If more were removed than kept, the answer is `CANNOT_TELL`.

## What it does not do

- Comparing with the code before the change does not show an error that was already there, nor what happens with inputs that code did not accept.
- It does not write the cases: it receives them.
- Other layouts, compiled code that has to be built, and missing values (NaN) in the answer need an adapter.
- Code that notices it is being tested can answer well here and badly elsewhere: the copy that is tested has no `.git` and no `__pycache__`. More than one answer to a case is noticed; one well-made false answer is not.
- Compiled code kept in `__pycache__` is only compared with its source for the version of Python that runs the test.
- The change runs in the same process as the adapter: it could alter a library that the adapter uses.
- The code under test runs with the same permissions as this tool: it could find the file of cases and copy the expected answers. Keep that file where the agent does not work, and look at any change that opens files without need.
- The cases of one run share a process: one that only works because another ran before it may not be noticed.
- A key `1` and a key `"1"` look the same, and so do a list and a tuple.
- The names of the rows of a table are not compared; with an adapter they can be.
- `NOT_REFUTED` does not mean correct.
- Who wrote the cases is declared, not proved.
- It is not a cage. Do not run code from someone who wants to do harm.

## Tests

```
python -m unittest discover -s tests
```
