"""Tries to refute a change with cases written by someone who did not write it, and looks at whether it broke what worked.

It does not invent the cases: it receives them. It never says "correct"; the best answer is NOT_REFUTED.

  NOT_REFUTED  every case passes, twice, and there were healthy cases to look at
  REFUTED      at least one case fails; the case is given so that anyone can repeat it
  CANNOT_TELL  the cases are not independent, there are no healthy cases, or something could not be run reliably
"""
from __future__ import annotations

import hashlib
import importlib.machinery
import json
import math
import os
import re
import shutil
import site
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from . import unchanged as _unchanged

NOT_REFUTED, REFUTED, CANNOT_TELL = "NOT_REFUTED", "REFUTED", "CANNOT_TELL"
KINDS = ("healthy", "wanted")
_WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_worker.py")
KEEP_ENV = "INDEPENDENT_CHANGE_CHECK_KEEP_ENV"      # names, separated by commas, of other variables the code under test needs
_MODULE = re.compile(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*\Z")
_NAME = re.compile(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*:[A-Za-z_]\w*(\.[A-Za-z_]\w*)*\Z")
ADAPTER = "case_adapter"
_CODE = (".py", ".pyw", ".pyd", ".so")      # what `import` accepts; .pyw only in Windows


class BadCases(ValueError):
    pass


def load_json(text: str) -> Any:
    """json.loads, but repeated keys and NaN/Infinity are errors."""
    def pairs(ps):
        d = dict(ps)
        if len(d) != len(ps):
            raise ValueError("repeated key")
        return d

    def constant(name):
        raise ValueError("value not allowed: " + name)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


def _finite(x: Any) -> bool:
    if isinstance(x, float):
        return math.isfinite(x)
    if isinstance(x, list):
        return all(map(_finite, x))
    if isinstance(x, dict):
        return all(isinstance(k, str) and _finite(v) for k, v in x.items())
    return x is None or isinstance(x, (str, int))


def _tolerance(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < math.inf      # NaN fails the comparison


def check_cases(c: Any) -> dict:
    """{"change_author", "case_author", "author_saw_the_change": bool, "target": "module:function", "tolerance": n,
        "cases": [{"id", "kind": "healthy" | "wanted", "input": {name: value}, "expected": value, "why": text}],
        "adapter": {"module": the module it tests, "code": text},      (only if it is needed)
        "unchanged": what the function receives, if the change must not alter results; see unchanged.py      (optional)
        "excluded": [{"id", "why"}]}      cases that were removed, for example by `validate`      (optional)

    adapter: a small program by the author of the cases, for functions that receive or return tables or other objects. It is
    saved as case_adapter.py outside the project, and target must then be case_adapter:function.

    healthy: worked before and must go on working. wanted: failed before and the change must make it work."""
    if not isinstance(c, dict) or set(c) - {"adapter", "unchanged", "excluded"} != {"change_author", "case_author", "author_saw_the_change", "target", "tolerance", "cases"}:
        raise BadCases("the file must have exactly: change_author, case_author, author_saw_the_change, target, tolerance, cases; and adapter, unchanged or excluded, if they are needed")
    if not all(isinstance(c[k], str) and _who(c[k]) for k in ("change_author", "case_author")) or type(c["author_saw_the_change"]) is not bool:
        raise BadCases("the authors must be text and author_saw_the_change true or false")
    if not isinstance(c["target"], str) or not _NAME.match(c["target"]):
        raise BadCases("target must be module:function")
    if (c["target"].split(":")[0] == ADAPTER) != ("adapter" in c):
        raise BadCases("with an adapter, and only then, target must be case_adapter:function")
    if "adapter" in c:
        a = c["adapter"]
        if not isinstance(a, dict) or set(a) != {"module", "code"} or not all(isinstance(v, str) and v.strip() for v in a.values()) or not _MODULE.match(a["module"]) or a["module"] == ADAPTER:
            raise BadCases("adapter needs exactly: module (the one it tests) and code")
    if "unchanged" in c and _unchanged.problem(c["unchanged"]):
        raise BadCases(_unchanged.problem(c["unchanged"]))
    if not isinstance(c.get("excluded", []), list) or not all(isinstance(x, dict) and set(x) == {"id", "why"} and all(isinstance(v, str) for v in x.values()) for x in c.get("excluded", [])):
        raise BadCases("each excluded case needs exactly: id, why")
    if not _tolerance(c["tolerance"]):
        raise BadCases("the tolerance must be a finite number, 0 or more")
    if not isinstance(c["cases"], list) or not c["cases"]:
        raise BadCases("there are no cases")
    for x in c["cases"]:
        if not isinstance(x, dict) or set(x) != {"id", "kind", "input", "expected", "why"} or x["kind"] not in KINDS:
            raise BadCases("each case needs exactly: id, kind (healthy or wanted), input, expected, why")
        if not isinstance(x["id"], str) or not x["id"] or not isinstance(x["why"], str) or not isinstance(x["input"], dict) or not _finite([x["input"], x["expected"]]):
            raise BadCases("case %r is malformed" % x["id"])
    if len({x["id"] for x in c["cases"]}) != len(c["cases"]):
        raise BadCases("two cases share the same id")
    return c


def folder_fingerprint(folder: str) -> str:
    h = hashlib.sha256()
    names = sorted(os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/") for d, _, ns in os.walk(folder) for n in ns)
    for n in names:
        with open(os.path.join(folder, n), "rb") as f:
            h.update(("%s\0%s\n" % (n, hashlib.sha256(f.read()).hexdigest())).encode("utf-8"))
    return h.hexdigest()


def same(got: Any, want: Any, tol: float) -> bool:
    if isinstance(got, bool) or isinstance(want, bool) or got is None or want is None:
        return got is want
    if isinstance(got, (int, float)) and isinstance(want, (int, float)):
        return math.isfinite(tol) and _finite([got, want]) and abs(Fraction(got) - Fraction(want)) <= Fraction(tol)      # exact, also with huge numbers
    if isinstance(got, list) and isinstance(want, list):
        return len(got) == len(want) and all(same(a, b, tol) for a, b in zip(got, want))
    if isinstance(got, dict) and isinstance(want, dict):
        return set(got) == set(want) and all(same(got[k], want[k], tol) for k in want)
    return type(got) is type(want) and got == want


def _equal(a: Any, b: Any) -> bool:
    """The same result, except for the last digits of a decimal."""
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(_equal, a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_equal(a[k], b[k]) for k in a)
    size = max([1, *(abs(x) for x in (a, b) if isinstance(x, (int, float)) and _finite(x))])
    return same(a, b, 1e-9 * size)


def _places(folder: str, module: str) -> list[str]:
    """Where the first part of the name of the module is: in the folder itself, in src/, or in both."""
    top, out = module.split(".")[0], []
    for place in (".", "src"):
        where = os.path.join(folder, place)
        for n in os.listdir(where) if os.path.isdir(where) else []:
            p = os.path.join(where, n)
            if (n.split(".")[0] == top and n.endswith(_CODE) and os.path.isfile(p)) or (n == top and any(f.endswith(_CODE) for _, _, fs in os.walk(p) for f in fs)):
                out.append(place)
                break
    return out


def _who(name: str) -> str:
    """The name of an author without what the eye cannot see: capitals, spaces, invisible characters, other shapes of the same letter."""
    return " ".join("".join(c for c in unicodedata.normalize("NFKC", name) if c.isprintable() or c.isspace()).split()).casefold()


def _modules(folder: str, place: str) -> set[str]:
    """The names that `import` would find in that place."""
    where = os.path.join(folder, place)
    names = os.listdir(where) if os.path.isdir(where) else []
    return {n.split(".")[0] for n in names if n.endswith(_CODE) or (os.path.isdir(os.path.join(where, n)) and any(f.split(".")[0] == "__init__" and f.endswith(_CODE) for f in os.listdir(os.path.join(where, n))))}


def _hides(names: set[str]) -> list[str]:
    """Those that are also the name of a library of Python or of an installed one."""
    installed = importlib.machinery.PathFinder.find_spec
    return sorted(n for n in names if n not in ("test", "tests") and (n in sys.stdlib_module_names or getattr(installed(n, site.getsitepackages()), "origin", None)))


def _compiled(folder: str) -> dict:
    """Compiled files (.pyc) that Python would use without looking at a source: those outside __pycache__, and those
    inside whose mark (a 1 in byte 4) tells Python not to compare them with the source. The copy leaves them all out."""
    out = {}
    for d, subs, files in os.walk(folder):
        subs[:] = [s for s in subs if s != ".git"]
        for n in files:
            if n.endswith(".pyc"):
                with open(os.path.join(d, n), "rb") as f:
                    b = f.read()
                if os.path.basename(d) != "__pycache__" or b[4:5] == b"\x01":
                    out[os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/")] = hashlib.sha256(b).hexdigest()
    return out


def _cached(folder: str) -> list[str]:
    """Those of __pycache__ that Python would use and that do not say the same as their source."""
    if not any("__pycache__" in subs for _, subs, _ in os.walk(folder)):
        return []
    try:
        p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_cached.py"), os.path.abspath(folder)],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        return json.loads(p.stdout) if p.returncode == 0 else ["__pycache__"]
    except (subprocess.TimeoutExpired, ValueError):
        return ["__pycache__"]


def _run(folder: str, target: str, cases: list, seconds: float, adapter: dict | None = None) -> dict:
    """{id: answer}. Works on a copy; a case without an answer does not appear."""
    module, function = target.split(":")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        copy, job, answers = (os.path.join(d, n) for n in ("copy", "job.json", "answers.jsonl"))
        shutil.copytree(folder, copy, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))      # old compiled code could answer for the new
        tested = adapter["module"] if adapter else module
        path = [os.path.normpath(os.path.join(copy, (_places(folder, tested) or ["."])[0]))]
        if adapter:                                 # outside the project and first in the path: the change cannot bring one of its own
            path.insert(0, os.path.join(d, "adapter"))
            os.mkdir(path[0])
            with open(os.path.join(path[0], ADAPTER + ".py"), "x", encoding="utf-8", newline="\n") as f:
                f.write(adapter["code"])
        with open(job, "w", encoding="utf-8") as f:
            json.dump({"module": module, "function": function, "path": path, "tested": adapter["module"] if adapter else None, "cases": [{"id": c["id"], "input": c["input"]} for c in cases]}, f)
        keep = {"PATH", "SYSTEMROOT", "PATHEXT", "LANG", "LC_ALL", "LD_LIBRARY_PATH"}        # nothing else: there may be secrets
        keep |= {x.strip().upper() for x in os.environ.get(KEEP_ENV, "").split(",") if x.strip()}
        env = {k: v for k, v in os.environ.items() if k.upper() in keep}
        env.update(TEMP=d, TMP=d, TMPDIR=d, HOME=d, USERPROFILE=d)
        try:
            subprocess.run([sys.executable, "-s", "-B", _WORKER, copy, job, answers], env=env, cwd=d, timeout=seconds, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0)
        except subprocess.TimeoutExpired:
            pass
        out = {}
        if os.path.exists(answers):
            with open(answers, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        a = json.loads(line)
                        i = a.pop("id")
                        out[i] = {"twice": True} if i in out else a
                    except (ValueError, KeyError, AttributeError, TypeError):      # the code under test may have written it
                        pass
        return out


@dataclass
class Result:
    verdict: str
    passed: int = 0
    total: int = 0
    counterexamples: list[dict] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    compared: int = 0           # inputs on which the code before and after was compared; 0 if it was not asked for
    excluded: int = 0           # cases removed before the check
    limits: list[str] = field(default_factory=lambda: [
        "not refuted does not mean correct: it only covers these cases",
        "who wrote the cases, and whether they saw the change, is declared; it is not proved here",
        "the cases of one run share a process: one that only works because another ran before it may not be noticed",
        "a key 1 and a key \"1\" look the same here, and so do a list and a tuple",
        "the names of the rows of a table are not compared",
        "comparing with the code before the change does not show an error that was already there, nor what happens with inputs that code did not accept",
        "code that notices it is being tested can answer well here and badly elsewhere; the copy tested has no .git and no __pycache__",
        "the change runs in the same process as the adapter: it could alter a library that the adapter uses",
        "compiled code kept in __pycache__ is only compared with its source for the version of Python that runs the test",
        "the code under test runs with the same permissions as this tool: it could find the file of cases and copy the expected answers",
        "the change runs in a separate process on a copy, but this is not a cage: do not run code from someone who wants to do harm"])


def validate(cases: Any, reference: str, target: str, seconds: float = 20.0) -> dict:
    """The same cases without those whose expected value is not what an independent reference gives; those go to `excluded`.

    `reference` is a folder with code that did not come from the change nor from the author of the cases, for example a call to
    a known library. The answer has no cases if none was left: `check` does not accept it, and nothing was tested."""
    c = check_cases(cases)
    got = _run(reference, target, c["cases"], seconds)
    good = [x for x in c["cases"] if "value" in got.get(x["id"], {}) and same(got[x["id"]]["value"], x["expected"], c["tolerance"])]
    kept = {x["id"] for x in good}
    gone = [{"id": x["id"], "why": "the expected value is not the one of the reference"} for x in c["cases"] if x["id"] not in kept]
    return {**c, "cases": good, **({"excluded": c.get("excluded", []) + gone} if gone else {})}


def _compare(before: str, after: str, c: dict, seconds: float) -> tuple[int, dict | None, int]:
    """How many inputs the code before the change answers, always the same; the shortest one on which the code after differs; and on how many
    it is not known, because the code after did not answer in time or there is more than one answer."""
    seed = hashlib.sha256((json.dumps(c["unchanged"], sort_keys=True) + folder_fingerprint(after)).encode("utf-8")).hexdigest()
    todo = [{"id": "unchanged %d" % i, "input": x} for i, x in enumerate(_unchanged.inputs(c["unchanged"], seed), 1)]
    one, two, new = _run(before, c["target"], todo, seconds, c.get("adapter")), _run(before, c["target"], todo[::-1], seconds, c.get("adapter")), _run(after, c["target"], todo, seconds, c.get("adapter"))
    valid = [x for x in todo if all("value" in r.get(x["id"], {}) for r in (one, two)) and _equal(one[x["id"]]["value"], two[x["id"]]["value"])]
    known = [x for x in valid if x["id"] in new and "twice" not in new[x["id"]]]
    differ = [x for x in known if not ("value" in new[x["id"]] and _equal(new[x["id"]]["value"], one[x["id"]]["value"]))]
    if not differ:
        return len(valid), None, len(valid) - len(known)
    x = min(differ, key=lambda x: len(json.dumps(x["input"])))
    return len(valid), {"id": x["id"], "kind": "healthy", "target": c["target"], "input": x["input"], "expected": one[x["id"]]["value"], "got": new[x["id"]], "why": c["unchanged"]["why"]}, len(valid) - len(known)


def check(before: str, after: str, cases: Any, seconds: float = 20.0) -> Result:
    """`before` and `after` are folders with the code before and after the change."""
    c = check_cases(cases)
    todo, tol, unknown = c["cases"], c["tolerance"], []
    healthy = [x for x in todo if x["kind"] == "healthy"]
    if _who(c["case_author"]) == _who(c["change_author"]):
        unknown.append("the cases were written by the author of the change")
    if c["author_saw_the_change"]:
        unknown.append("whoever wrote the cases had seen the change")
    if not healthy:
        unknown.append("there are no healthy cases: nobody looked at whether something broke")
    gone = len(c.get("excluded", []))
    if gone > len(todo):
        unknown.append("more cases were removed (%d) than kept (%d)" % (gone, len(todo)))
    for f in (before, after):
        if not os.path.isdir(f):
            raise NotADirectoryError(f)

    adapter = c.get("adapter")
    tested = adapter["module"] if adapter else c["target"].split(":")[0]
    places = [_places(f, tested) for f in (before, after)]
    if any(len(p) > 1 for p in places):
        return Result(CANNOT_TELL, 0, len(todo), [], unknown + ["%s is both in the folder and in src/: it is not known which one is used" % tested.split(".")[0]])
    if all(places) and places[0] != places[1]:
        return Result(CANNOT_TELL, 0, len(todo), [], unknown + ["the change moves %s in or out of src/: it is not known whether what is installed is what was tested" % tested.split(".")[0]])
    if all(places):
        here = places[0][0]
        unknown += ["the change brings %s, which takes the place of a library with that name" % n for n in _hides(_modules(after, here) - _modules(before, here) - {tested.split(".")[0]})]
    old_compiled = _compiled(before)
    unknown += ["the change brings compiled code that Python uses without looking at its source, and it was not tested: " + n for n, h in sorted(_compiled(after).items()) if old_compiled.get(n) != h]
    unknown += ["there is compiled code that does not say the same as its source, and Python would use it: " + n for n in _cached(after)]
    old = [_run(before, c["target"], cs, seconds, adapter) for cs in (todo, todo[::-1])]        # the second time in reverse order:
    new = [_run(after, c["target"], cs, seconds, adapter) for cs in (todo, todo[::-1])]         # answers must not depend on it
    bad, good = [], 0
    if any(a.get("elsewhere") for r in old for a in r.values()):
        return Result(CANNOT_TELL, 0, len(todo), [], unknown + ["the code to test (%s) was not found in the folder" % tested])
    for x in todo:
        def fits(a, x=x):
            return "value" in a and same(a["value"], x["expected"], tol)
        o, n = ([r.get(x["id"]) for r in rs] for rs in (old, new))
        if any(a and "twice" in a for a in o + n):
            unknown.append("%s: there is more than one answer; the code under test may have written its own" % x["id"])
            continue
        if None in o:
            unknown.append("%s: the code before the change did not answer in time" % x["id"])
        elif x["kind"] == "healthy" and not all(map(fits, o)):
            unknown.append("%s: it was not healthy; it already failed before the change%s" % (x["id"], next((" (%s)" % a["error"] for a in o if "error" in a), "")))
            continue
        elif any("unused" in a for a in o):        # only before the change: afterwards it may rightly rest on a library
            unknown.append("%s: the adapter did not run any function of the project" % x["id"])
            continue
        elif x["kind"] == "wanted" and any(map(fits, o)):
            unknown.append("%s: it already passed before; it does not show what the change fixes" % x["id"])
        if None in n:
            unknown.append("%s: the changed code did not answer (too slow, or it closed the program)" % x["id"])
        elif fits(n[0]) != fits(n[1]):
            unknown.append("%s: it passes one time and not the other" % x["id"])
        elif fits(n[0]):
            good += 1
        else:
            bad.append({"id": x["id"], "kind": x["kind"], "target": c["target"], "input": x["input"], "expected": x["expected"], "got": n[0], "why": x["why"]})
    compared = 0
    if "unchanged" in c:
        compared, difference, silent = _compare(before, after, c, seconds)
        if silent:
            unknown.append("the changed code did not answer, or gave more than one answer, on %d of the inputs made to compare it" % silent)
        if difference:
            bad.append(difference)
        elif compared < _unchanged.ENOUGH:
            unknown.append("the code before the change answered only %d of the %d inputs made to compare it" % (compared, _unchanged.INPUTS))
    return Result(REFUTED if bad else CANNOT_TELL if unknown else NOT_REFUTED, good, len(todo), bad, unknown, compared, gone)
