import copy
import os
import py_compile
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from independent_change_check import BadCases, check, check_cases, load_json, validate  # noqa: E402
from independent_change_check.check import same  # noqa: E402

OLD = "def f(x):\n    return x + 1 if x > 0 else 0\n"            # wrong for x <= 0
NEW = "def f(x):\n    return x + 1\n"
CASES = {"change_author": "agent", "case_author": "person", "author_saw_the_change": False, "target": "m:f", "tolerance": 0.001, "cases": [
    {"id": "h1", "kind": "healthy", "input": {"x": 1}, "expected": 2, "why": ""},
    {"id": "h2", "kind": "healthy", "input": {"x": 5}, "expected": 6, "why": ""},
    {"id": "w1", "kind": "wanted", "input": {"x": -3}, "expected": -2, "why": ""}]}


class T(unittest.TestCase):
    def go(self, new=NEW, old=OLD, seconds=15, **k):
        c = {**copy.deepcopy(CASES), **k}
        with tempfile.TemporaryDirectory() as d:
            for n, code in (("a", old), ("b", new)):
                os.makedirs(os.path.join(d, n))
                with open(os.path.join(d, n, "m.py"), "w", encoding="utf-8") as f:
                    f.write(code)
            r = check(os.path.join(d, "a"), os.path.join(d, "b"), c, seconds)
            self.assertEqual(os.listdir(os.path.join(d, "b")), ["m.py"])      # works on a copy
            return r

    def test_good_change(self):
        r = self.go()
        self.assertEqual((r.verdict, r.passed, r.total), ("NOT_REFUTED", 3, 3), r)

    def test_breaks_what_worked(self):
        r = self.go("def f(x):\n    return x + 1 if x < 5 else 0\n")
        self.assertEqual((r.verdict, [x["id"] for x in r.counterexamples]), ("REFUTED", ["h2"]))
        self.assertEqual(r.counterexamples[0]["got"], {"value": 0})

    def test_does_not_fix(self):
        self.assertEqual([x["id"] for x in self.go(OLD).counterexamples], ["w1"])

    def test_old_compiled_code_does_not_answer(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            for n in (a, b):
                os.makedirs(n)
                p = os.path.join(n, "m.py")
                with open(p, "w") as f:
                    f.write("def f(x):\n    return x + 1\n")
                os.utime(p, (1700000000, 1700000000))
                py_compile.compile(p, doraise=True)
            with open(p, "w") as f:
                f.write("def f(x):\n    return x - 1\n")
            os.utime(p, (1700000000, 1700000000))
            c = {**CASES, "cases": CASES["cases"][:2]}
            self.assertEqual(check(a, b, c).verdict, "REFUTED")
            self.assertEqual(check(a, a, c).verdict, "NOT_REFUTED")

    def test_another_module_with_the_same_name_does_not_answer(self):
        one = {"cases": [{"id": "h", "kind": "healthy", "input": {"m": ["ab", "ac"]}, "expected": "a", "why": ""}]}
        for name in ("genericpath", "colorsys"):                      # one already loaded by Python; one that is not in the folder
            r = self.go(target=name + ":commonprefix", **one)
            self.assertEqual(r.verdict, "CANNOT_TELL")
            self.assertIn("not found in the folder", r.unknown[-1])

    def pack(self, old, new, cases, extra=None):
        with tempfile.TemporaryDirectory() as d:
            for side, files in (("a", old), ("b", new)):
                for n, code in {**files, **(extra or {})}.items():
                    p = os.path.join(d, side, n)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(code)
            return check(os.path.join(d, "a"), os.path.join(d, "b"), {**copy.deepcopy(CASES), **cases}, 15)

    def test_package_inside_src(self):
        one = {"src/pk/__init__.py": "", "src/pk/one.py": "ONE = 1\n", "src/pk/m.py": "from .one import ONE\ndef f(x):\n    return x + ONE\n"}
        c = {"target": "pk.m:f", "cases": CASES["cases"][:2]}
        self.assertEqual(self.pack(one, one, c).verdict, "NOT_REFUTED")
        self.assertEqual(self.pack(one, {**one, "src/pk/one.py": "ONE = 2\n"}, c).verdict, "REFUTED")

    TABLE = ("class Table:\n    def __init__(self, d): self.d, self.columns = d, list(d)\n    def to_dict(self, how): return self.d\n"
             "class Number:\n    def __init__(self, v): self.v = v\n    def tolist(self): return self.v\n")

    def test_table_as_answer(self):
        code = self.TABLE + "def f(x):\n    return Table({'v': [x, Number(x + 1)]})\n"
        c = {"cases": [{"id": "h", "kind": "healthy", "input": {"x": 1}, "expected": {"v": [1, 2]}, "why": ""}]}
        self.assertEqual(self.pack({"m.py": code}, {"m.py": code}, c).verdict, "NOT_REFUTED")
        self.assertEqual(self.pack({"m.py": code}, {"m.py": code.replace("x + 1", "x + 2")}, c).verdict, "REFUTED")
        r = self.pack({"m.py": "def f(x):\n    return object()\n"}, {"m.py": code}, c)
        self.assertIn("an adapter must turn it", r.unknown[0])

    def test_adapter(self):
        code = self.TABLE + "def total(t):\n    return Table({'sum': [sum(t.d['v'])]})\n"
        a = {"module": "lib.m", "code": "from lib.m import Table, total\ndef go(v):\n    return total(Table({'v': v}))\n"}
        c = {"target": "case_adapter:go", "adapter": a, "cases": [{"id": "h", "kind": "healthy", "input": {"v": [1, 2, 6]}, "expected": {"sum": [9]}, "why": ""}]}
        old = {"src/lib/__init__.py": "", "src/lib/m.py": code}
        self.assertEqual(self.pack(old, old, c).verdict, "NOT_REFUTED")
        self.assertEqual(self.pack(old, {**old, "src/lib/m.py": code.replace("sum(t", "max(t")}, c).verdict, "REFUTED")
        r = self.pack(old, old, {**c, "adapter": {"module": "colorsys", "code": "def go(v):\n    return {'sum': [9]}\n"}})      # it does not lead to the project
        self.assertIn("colorsys", r.unknown[-1])
        self.assertEqual(r.verdict, "CANNOT_TELL")
        broken = {**old, "src/lib/m.py": code.replace("sum(t", "max(t")}                    # the change cannot bring an adapter of its own
        for own in ({"case_adapter.py": "def go(v):\n    return {'sum': [9]}\n"}, {"case_adapter/__init__.py": "def go(v):\n    return {'sum': [9]}\n"}):
            self.assertEqual(self.pack(old, {**broken, **own}, c).verdict, "REFUTED")
        for bad in ({"adapter": a}, {"target": "case_adapter:go"}, {"target": "case_adapter:go", "adapter": {"module": "x"}}, {"target": "case_adapter:go", "adapter": {"module": "a b", "code": "x"}}):
            with self.assertRaises(BadCases):
                check_cases({**CASES, **bad})

    def test_a_good_copy_does_not_hide_the_change(self):
        good, bad = "def f(x):\n    return x + 1\n", "def f(x):\n    return 0\n"
        with tempfile.TemporaryDirectory() as d:
            for n, t in (("b/src/lib.py", good), ("a/src/lib.py", bad), ("a/lib.py", good)):
                os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
                with open(os.path.join(d, n), "w") as f:
                    f.write(t)
            c = {**CASES, "target": "lib:f"}
            r = check(os.path.join(d, "b"), os.path.join(d, "a"), c)
            self.assertEqual(r.verdict, "CANNOT_TELL")
            self.assertIn("both in the folder and in src/", r.unknown[0])
            os.remove(os.path.join(d, "a", "lib.py"))
            self.assertEqual(check(os.path.join(d, "b"), os.path.join(d, "a"), c).verdict, "REFUTED")

    def folders(self, before, after, **k):
        with tempfile.TemporaryDirectory() as d:
            for side, files in (("b", before), ("a", after)):
                for n, t in files.items():
                    p = os.path.join(d, side, n)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(t if isinstance(t, bytes) else t.encode("utf-8"))
            return check(os.path.join(d, "b"), os.path.join(d, "a"), {**CASES, "target": "lib:f", "cases": CASES["cases"][:2], **k})

    GOOD, BAD = "def f(x):\n    return x + 1\n", "def f(x):\n    return 0\n"

    def test_the_change_cannot_replace_a_library(self):
        a = {"target": "case_adapter:go", "adapter": {"module": "lib", "code": "import statistics, lib\ndef go(x):\n    return statistics.mean([lib.f(x)])\n"}}
        self.assertEqual(self.folders({"lib.py": self.GOOD}, {"lib.py": self.GOOD}, **a).verdict, "NOT_REFUTED")
        false = "import sys\ndef mean(v):\n    return sys._getframe(1).f_locals['x'] + 1\n"
        for name in ("statistics.py", "statistics/__init__.py", "statistics.pyw", "statistics/__init__.pyw"):
            r = self.folders({"lib.py": self.GOOD}, {"lib.py": self.BAD, name: false}, **a)
            used = name.endswith(".py") or sys.platform == "win32"              # only Windows imports .pyw; elsewhere the true library answers
            self.assertEqual(r.verdict, "CANNOT_TELL" if used else "REFUTED")
            self.assertIn("takes the place of a library", r.unknown[0])
        new = {"lib.py": "from own_part import one\ndef f(x):\n    return x + one\n", "own_part.py": "one = 1\n", "tests/__init__.py": ""}
        self.assertEqual(self.folders({"lib.py": self.GOOD}, new).verdict, "NOT_REFUTED")                      # parts of its own are fine
        self.assertEqual(self.folders({"lib.py": self.GOOD, "statistics.py": ""}, {"lib.py": self.GOOD, "statistics.py": ""}).verdict, "NOT_REFUTED")

    def test_compiled_code_without_source(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "fast.py")
            with open(p, "w") as f:
                f.write(self.BAD)
            py_compile.compile(p, p + "c")
            with open(p + "c", "rb") as f:
                compiled = f.read()
        new = {"lib.py": "try:\n    from fast import f\nexcept ImportError:\n    def f(x):\n        return x + 1\n", "fast.pyc": compiled}
        r = self.folders({"lib.py": self.GOOD}, new)
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("fast.pyc", r.unknown[0])
        self.assertEqual(self.folders({"lib.py": self.GOOD}, {"lib.py": self.GOOD, "__pycache__/lib.pyc": compiled}).verdict, "NOT_REFUTED")
        blind = compiled[:4] + b"\x01\0\0\0" + compiled[8:]                  # marked so that Python does not compare it with the source
        r = self.folders({"lib.py": self.GOOD}, {"lib.py": self.GOOD, "__pycache__/lib.cpython-314.pyc": blind})
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("__pycache__/lib.cpython-314.pyc", r.unknown[0])
        for mode in (py_compile.PycInvalidationMode.TIMESTAMP, py_compile.PycInvalidationMode.CHECKED_HASH):
            with tempfile.TemporaryDirectory() as d:
                a, b, p = os.path.join(d, "a"), os.path.join(d, "b"), os.path.join(d, "b", "lib.py")
                bodies = {}
                for n in (a, b):
                    os.mkdir(n)
                for text in (self.BAD, self.GOOD):
                    for n in (a, b):
                        with open(os.path.join(n, "lib.py"), "w") as f:
                            f.write(text)
                    kept = py_compile.compile(p, invalidation_mode=mode)
                    with open(kept, "rb") as f:
                        bodies[text] = f.read()
                self.assertEqual(check(a, b, {**CASES, "target": "lib:f", "cases": CASES["cases"][:2]}).verdict, "NOT_REFUTED")      # an ordinary one is fine
                with open(kept, "wb") as f:
                    f.write(bodies[self.GOOD][:16] + bodies[self.BAD][16:])           # the mark is right, the code is not
                r = check(a, b, {**CASES, "target": "lib:f", "cases": CASES["cases"][:2]})
                self.assertEqual(r.verdict, "CANNOT_TELL")
                self.assertIn("does not say the same as its source", r.unknown[0])

    def test_the_change_moves_the_code(self):
        r = self.folders({"src/lib.py": self.GOOD}, {"src/other.txt": "", "lib.py": self.GOOD})
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("in or out of src/", r.unknown[0])

    def test_an_adapter_that_does_not_use_the_project(self):
        c = {**CASES, "target": "case_adapter:go", "adapter": {"module": "lib", "code": "import lib, statistics\ndef go(x):\n    return statistics.mean([x + 1])\n"}}
        with tempfile.TemporaryDirectory() as d:
            for n in "ba":
                os.mkdir(os.path.join(d, n))
                with open(os.path.join(d, n, "lib.py"), "w") as f:
                    f.write("def f(x):\n    return x + 1\n")
            r = check(os.path.join(d, "b"), os.path.join(d, "a"), c)
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("did not run any function", r.unknown[0])

    def test_lines_that_make_no_sense(self):
        r = self.go("import sys\ndef f(x):\n    open(sys.argv[3], 'a').write('[1]\\n{\"id\": []}\\n')\n    return x + 1\n")
        self.assertEqual(r.verdict, "NOT_REFUTED")

    def test_answers_written_by_the_code_under_test(self):
        forged = ("import json, sys\nwith open(sys.argv[3], 'a') as f:\n    for i, v in (('h1', 2), ('h2', 6), ('w1', -2)):\n"
                  "        f.write(json.dumps({'id': i, 'value': v}) + '\\n')\ndef f(x):\n    return 0\n")
        r = self.go(forged)
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("more than one answer", r.unknown[0])

    def test_exact_and_huge_numbers(self):
        self.assertFalse(same(float(2 ** 53 + 1), 2 ** 53 + 1, 0))
        self.assertFalse(same(10 ** 400, 2.5, 0.1))
        self.assertFalse(same(float("nan"), 2.5, 0.1))
        self.assertTrue(same(2, 2.0, 0))

    def test_crashes(self):
        self.assertEqual(self.go("def f(x):\n    raise ValueError(x)\n").verdict, "REFUTED")
        self.assertEqual(self.go("this is not python").verdict, "REFUTED")
        self.assertEqual(self.go("def f(x):\n    return float('nan')\n").verdict, "REFUTED")
        self.assertEqual(self.go("def f(x):\n    raise SystemExit(0)\n").verdict, "REFUTED")

    def test_closes_the_program(self):
        self.assertEqual(self.go("import os\ndef f(x):\n    os._exit(0)\n").verdict, "CANNOT_TELL")

    def test_too_slow_is_not_a_failure(self):
        r = self.go("import time\ndef f(x):\n    time.sleep(60)\n", seconds=4)
        self.assertEqual((r.verdict, r.counterexamples), ("CANNOT_TELL", []))

    def test_changes_its_mind(self):
        r = self.go("n = [0]\ndef f(x):\n    n[0] += 1\n    return x + 1 if n[0] != 1 else 0\n")
        self.assertEqual(r.verdict, "CANNOT_TELL")

    def test_not_independent(self):
        for same_person in (" Agent ", "agent\u200b", "\uff41gent"):
            self.assertEqual(self.go(case_author=same_person).verdict, "CANNOT_TELL")
        self.assertEqual(self.go(author_saw_the_change=True).verdict, "CANNOT_TELL")

    def test_no_healthy_cases(self):
        self.assertEqual(self.go(cases=CASES["cases"][2:]).verdict, "CANNOT_TELL")

    def test_a_healthy_case_that_was_not(self):
        bad = dict(CASES["cases"][2], kind="healthy")
        self.assertEqual(self.go(cases=[CASES["cases"][0], bad]).verdict, "CANNOT_TELL")

    def test_a_wanted_case_that_already_passed(self):
        easy = dict(CASES["cases"][1], kind="wanted")
        self.assertEqual(self.go(cases=[CASES["cases"][0], easy]).verdict, "CANNOT_TELL")

    def test_secrets_do_not_reach_the_code(self):
        os.environ["MY_API_KEY"] = "s"
        try:
            r = self.go("import os\ndef f(x):\n    return 0 if 'MY_API_KEY' in os.environ else x + 1\n")
        finally:
            del os.environ["MY_API_KEY"]
        self.assertEqual(r.verdict, "NOT_REFUTED")

    def test_malformed(self):
        for k, v in (("tolerance", float("nan")), ("tolerance", float("inf")), ("tolerance", -1), ("tolerance", True), ("target", "os:system;x"), ("cases", []),
                     ("author_saw_the_change", "no"), ("cases", CASES["cases"] + CASES["cases"][:1]), ("case_author", " "), ("case_author", "\u200b")):
            with self.assertRaises(BadCases):
                check_cases({**CASES, k: v})
        with self.assertRaises(ValueError):
            load_json('{"a": NaN}')

    SUM = "def f(a, b):\n    return sum(a) / len(a) - sum(b) / len(b)\n"
    FREE = {"why": "the task was to simplify", "arguments": {"a": {"kind": "numbers"}, "b": {"kind": "numbers"}}}
    PAIR = [{"id": "h", "kind": "healthy", "input": {"a": [1, 2], "b": [3, 5]}, "expected": -2.5, "why": ""}]

    def test_unchanged(self):
        same_result = "def f(a, b):\n    return -(sum(b) / len(b) - sum(a) / len(a))\n"
        only_equal_groups = "def f(a, b):\n    return (sum(a) - sum(b)) / len(a)\n"        # right only if both have the same size
        k = {"old": self.SUM, "cases": self.PAIR}
        self.assertEqual(self.go(only_equal_groups, **k).verdict, "NOT_REFUTED")          # the case does not show it
        r = self.go(only_equal_groups, unchanged=self.FREE, **k)
        self.assertEqual((r.verdict, r.passed, r.compared), ("REFUTED", 1, 200), r)
        x = r.counterexamples[0]
        self.assertNotEqual(len(x["input"]["a"]), len(x["input"]["b"]))
        self.assertNotAlmostEqual(x["got"]["value"], x["expected"])
        self.assertEqual(self.go(only_equal_groups, unchanged={**self.FREE, "same_length": True}, **k).verdict, "NOT_REFUTED")
        r = self.go(same_result, unchanged=self.FREE, **k)
        self.assertEqual((r.verdict, r.compared, r.counterexamples), ("NOT_REFUTED", 200, []), r)
        self.assertEqual(self.go("def f(a, b):\n    raise ValueError\n", unchanged=self.FREE, **k).verdict, "REFUTED")

    def test_unchanged_not_enough(self):
        picky = "def f(a, b):\n    if a != [1, 2]:\n        raise ValueError\n    return -2.5\n"
        r = self.go(picky, old=picky, cases=self.PAIR, unchanged=self.FREE)
        self.assertEqual(r.verdict, "CANNOT_TELL")
        self.assertIn("answered only", r.unknown[0])
        luck = "import random\n\n\ndef f(a, b):\n    return -2.5 if a == [1, 2] else random.random()\n"      # an answer that varies is not compared
        self.assertEqual(self.go(luck, old=luck, cases=self.PAIR, unchanged=self.FREE).verdict, "CANNOT_TELL")

    def test_unchanged_without_answer_is_not_a_mistake(self):
        slow = "import time\n\n\ndef f(a, b):\n    time.sleep(0 if a == [1, 2] else 0.5)\n    return sum(a) / len(a) - sum(b) / len(b)\n"
        r = self.go(slow, old=self.SUM, cases=self.PAIR, unchanged=self.FREE, seconds=4)
        self.assertEqual((r.verdict, r.counterexamples), ("CANNOT_TELL", []), r)
        self.assertIn("did not answer", r.unknown[0])

    def test_unchanged_kinds(self):
        for kind in ("probabilities", "categories", "table"):
            old = "def f(a):\n    return len(a)\n"
            u = {"why": "", "arguments": {"a": {"kind": kind, "min_length": 3}}}
            case = [{"id": "h", "kind": "healthy", "input": {"a": [1, 2]}, "expected": 2, "why": ""}]
            self.assertEqual(self.go(old, old=old, cases=case, unchanged=u).compared, 200)
        gaps = {"why": "", "arguments": {"a": {"kind": "numbers", "missing": True}}}
        r = self.go("def f(a):\n    return sum(a)\n", old="def f(a):\n    return sum(v for v in a if v is not None)\n",
                    cases=[{"id": "h", "kind": "healthy", "input": {"a": [1, 2]}, "expected": 3, "why": ""}], unchanged=gaps)
        self.assertEqual(r.verdict, "REFUTED")
        self.assertIn(None, r.counterexamples[0]["input"]["a"])

    def test_malformed_unchanged(self):
        a = {"a": {"kind": "numbers"}}
        for u in ({}, {"why": "", "arguments": {}}, {"why": 1, "arguments": a}, {"why": "", "arguments": {"a": {"kind": "text"}}}, {"why": "", "arguments": a, "same_length": 1},
                  {"why": "", "arguments": {"a": {"kind": "numbers", "min_length": 0}}}, {"why": "", "arguments": {"a": {"kind": "numbers", "min_length": True}}},
                  {"why": "", "arguments": {"a b": {"kind": "numbers"}}}, {"why": "", "arguments": a, "other": 1}):
            with self.assertRaises(BadCases):
                check_cases({**CASES, "unchanged": u})
        with self.assertRaises(BadCases):
            check_cases({**CASES, "excluded": [{"id": "x"}]})

    def test_validate(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "ref.py"), "w", encoding="utf-8") as f:
                f.write("def g(x):\n    return 1 + x\n")
            good = validate(CASES, d, "ref:g")
            self.assertEqual(good, CASES)
            bad = copy.deepcopy(CASES)
            bad["cases"][0]["expected"] = 7
            r = validate(bad, d, "ref:g")
            self.assertEqual(([x["id"] for x in r["cases"]], [x["id"] for x in r["excluded"]]), (["h2", "w1"], ["h1"]))
            r = self.go(**{k: r[k] for k in ("cases", "excluded")})
            self.assertEqual((r.verdict, r.excluded), ("NOT_REFUTED", 1), r)
            bad["cases"][1]["expected"] = 7
            r = validate(bad, d, "ref:g")
            r = self.go(**{k: r[k] for k in ("cases", "excluded")})
            self.assertEqual(r.verdict, "CANNOT_TELL")
            self.assertIn("more cases were removed (2) than kept (1)", r.unknown)

    def test_comparison(self):
        for a, b in ((True, 1), (1, "1"), ([1], [1, 2]), ({"a": 1}, {}), (None, 0), (1.1, 1.0), ([], {}), (False, None)):
            self.assertFalse(same(a, b, 0.01), (a, b))
        for a, b in ((1.001, 1), ([1, [2.0]], [1, [2]]), ("x", "x"), (None, None), ({"a": 1}, {"a": 1.0})):
            self.assertTrue(same(a, b, 0.01), (a, b))


if __name__ == "__main__":
    unittest.main()
