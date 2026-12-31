# Changelog

## 0.3.0

- New optional `unchanged`: for changes that must not alter results, compares the code before and after on 200 inputs made from a description of what the function receives.
- New `validate`: removes cases whose expected value is not the one of an independent reference, and says how many. If more are removed than kept, the answer is `CANNOT_TELL`.
- Files of cases written for 0.2.8 give the same answers.

## 0.2.8 (first public version)

- `_cached()` skips spawning its helper subprocess when the folder under test has no `__pycache__` directory and there is nothing to compare; results do not change. On one Windows computer, three calls of `check()` went from 38.7 s to 23.7 s in total.
- README version aligned with package version.

## 0.2.7 (not released)

- New stated limit: the code under test could read the file of cases and copy the expected answers. How things are checked does not change.

## 0.2.4 (not released)

- Compiled code in `__pycache__` that does not say the same as its source gives `CANNOT_TELL`, whatever way Python has of trusting it.
- The test of `.pyw` files expects what each system does: only Windows imports them.

## 0.2.3 (not released)

- `statistics.pyw` or `statistics/__init__.pyw` also count as the name of a library: Windows imports them.
- Compiled code inside `__pycache__` that Python uses without comparing it with its source gives `CANNOT_TELL`.
- New stated limit: the change can alter a library that the adapter uses.

## 0.2.2 (not released)

- A change that brings a file with the name of a library gives `CANNOT_TELL`: it could correct the answers in the adapter.
- Compiled code without its source gives `CANNOT_TELL`: the copy leaves it out.
- A change that moves the code in or out of `src/` gives `CANNOT_TELL`.
- The names of the authors are compared without invisible characters or other shapes of the same letter.

## 0.2.1 (not released)

- A package that is both in the folder and in `src/` gives `CANNOT_TELL`: a good copy could hide a broken one.
- The adapter is kept outside the project, so the change cannot replace it.
- An adapter that runs no function of the project before the change gives `CANNOT_TELL`.
- A table with two columns of the same name is not compared.
- Lines without sense written by the code under test no longer stop the check.

## 0.2.0 (not released)

- Code inside `src/` can be tested.
- Tables and arrays of other libraries can be compared as answers.
- Optional `adapter`, written by the author of the cases, for functions that receive tables or other objects.
- More than one answer to the same case gives `CANNOT_TELL`.
- The reason why a healthy case already failed is shown.

## 0.1.0 (not released)

- First version.
