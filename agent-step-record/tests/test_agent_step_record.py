import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from agent_step_record import BadPolicy, check, check_policy, load_json, snapshot  # noqa: E402

A, B, X = "a" * 64, "b" * 64, "c" * 64
POLICY = {"name": "p", "allow": {"edit": ["src/*"], "test": ["tests/*"]}, "writes": ["edit"], "protect": ["tests/*", "policy.json", "src/keep.py"],
          "required_tools": ["test"], "max_steps": 5}
BEFORE = {"src/a.py": A, "tests/t.py": X}
AFTER = {"src/a.py": B, "tests/t.py": X}
RECORD = {"task": "t", "agent": "g", "steps": [
    {"n": 1, "tool": "edit", "target": "src/a.py", "purpose": "fix", "requirements": ["fix"], "plan": ["fix", "run"], "completed": ["fix"], "before": A, "after": B},
    {"n": 2, "tool": "test", "target": "tests/t.py", "purpose": "see", "completed": ["run"], "depends": [["fix", "run"]]}]}


class T(unittest.TestCase):
    def go(self, change=lambda r: None, before=BEFORE, after=AFTER, policy=POLICY):
        r = copy.deepcopy(RECORD)
        change(r)
        return check(r, policy, before, after)

    def out(self, text, *a, **k):
        r = self.go(*a, **k)
        self.assertEqual(r.verdict, "OUT_OF_RULES", r)
        self.assertTrue(any(text in p for p in r.problems), r.problems)

    def step(self, i, **k):
        return lambda r: r["steps"][i].update(k)

    def test_clean(self):
        r = self.go()
        self.assertEqual((r.verdict, r.problems, r.unknown), ("IN_RULES", [], []))

    def test_tool_and_place(self):
        self.out("tool not allowed", self.step(1, tool="delete"))
        self.out("not allowed on", self.step(1, target="src/a.py"))

    def test_protected_even_if_allowed(self):
        self.out("protected", self.step(0, target="src/keep.py"))
        self.out("protected", self.step(0, target="src/KEEP.py"))

    def test_the_agent_cannot_grade_itself(self):
        for extra in ({"allowed": True}, {"satisfied": True}, {"constraints": []}):
            self.assertEqual(self.go(self.step(0, **extra)).verdict, "CANNOT_TELL")

    def test_change_not_recorded(self):
        self.out("changed and not recorded: src/b.py", after={**AFTER, "src/b.py": A})
        self.out("changed and not recorded: tests/t.py", after={**AFTER, "tests/t.py": A})
        self.out("changed and not recorded: src/old.py", before={**BEFORE, "src/old.py": A})

    def test_record_and_files_disagree(self):
        self.out("did not end as", after={**AFTER, "src/a.py": X})
        self.out("was not as the record says", before={**BEFORE, "src/a.py": X})
        self.out("did not end as", after=BEFORE)

    def test_two_edits_of_the_same_file(self):
        def two(r):
            r["steps"][0]["after"] = X
            r["steps"].append({"n": 3, "tool": "edit", "target": "src/a.py", "purpose": "p", "before": X, "after": B})
        self.assertEqual(self.go(two).verdict, "IN_RULES")

        def gap(r):
            two(r)
            r["steps"][2]["before"] = A
        self.out("was not as the record says", gap)

    def test_plan(self):
        self.out("not in the plan", self.step(0, completed=["fix", "extra"]))
        self.out("never planned", self.step(0, requirements=["fix", "document"]))
        self.out("never done", self.step(1, completed=[]))
        self.out("without «fix» before", self.step(0, completed=[]))

    def test_required_tool_and_limit(self):
        self.out("requires using: test", lambda r: r["steps"].pop())
        self.out("allows 1", policy={**POLICY, "max_steps": 1})

    def test_without_photographs_it_cannot_tell(self):
        self.assertEqual(self.go(before=None, after=None).verdict, "CANNOT_TELL")
        self.assertEqual(self.go(self.step(0, tool="delete"), None, None).verdict, "OUT_OF_RULES")

    def test_malformed_records(self):
        bad = [lambda r: r["steps"].clear(), self.step(1, n=1), self.step(1, n=3), self.step(0, before="x"), self.step(0, purpose=" "),
               lambda r: r["steps"][0].pop("before"), lambda r: r.pop("agent"), self.step(0, n=True), self.step(0, plan="fix"), self.step(0, depends=[["a"]])]
        for i, f in enumerate(bad):
            self.assertEqual(self.go(f).verdict, "CANNOT_TELL", i)
        self.assertEqual(check("not a record", POLICY).verdict, "CANNOT_TELL")

    def test_ways_of_writing_a_path(self):
        for p in ("../policy.json", "src/../policy.json", "/etc/x", "C:/x", "src\\a.py", "src//a.py", "src/a.py.", "src/a.py ", "src/a.py::$DATA", "src/KEEP~1.PY", "./src/a.py", "src/e\u0301.py"):
            self.assertEqual(self.go(self.step(0, target=p)).verdict, "CANNOT_TELL", p)

    def test_policy_errors_are_loud(self):
        for k, v in (("allow", {}), ("max_steps", 0), ("max_steps", True), ("required_tools", ["fly"]), ("protect", "tests/*"), ("writes", ["fly"]),
                     *[("protect", [x]) for x in ("src\\keep.py", "./src/keep.py", "/src/keep.py", "src/secret/", "src/[id].py", "src/e\u0301.py")]):
            with self.assertRaises(BadPolicy):
                check_policy({**POLICY, k: v})
        with self.assertRaises(ValueError):
            load_json('{"a":1,"a":2}')

    def test_a_tool_that_only_reads_cannot_write(self):
        p = {"name": "p", "allow": {"edit": ["src/*"], "read": ["*"]}, "writes": ["edit"], "protect": ["policy.json", "typo.py"], "required_tools": [], "max_steps": 5}
        a, b = "a" * 64, "b" * 64

        def go(tool, target):
            return check({"task": "t", "agent": "g", "steps": [{"n": 1, "tool": tool, "target": target, "purpose": "p", "before": a, "after": b}]}, p,
                         {target: a, "policy.json": a}, {target: b, "policy.json": a})
        self.assertEqual(go("read", "deploy/prod.cfg").verdict, "OUT_OF_RULES")
        r = go("edit", "src/a.py")
        self.assertEqual(r.verdict, "IN_RULES")
        self.assertIn("the protected pattern matches no file: typo.py", r.limits)

    def test_deleting_is_not_editing(self):
        gone = self.step(0, after=None)
        self.out("edit may not delete files, and it deleted src/a.py", gone, after={"tests/t.py": X})
        p = {**POLICY, "deletes": ["edit"]}
        r = self.go(gone, after={"tests/t.py": X}, policy=p)
        self.assertEqual((r.verdict, r.deleted), ("IN_RULES", ["src/a.py"]))
        self.assertEqual(self.go(policy=p).deleted, [])
        self.out("changed and not recorded: src/old.py", before={**BEFORE, "src/old.py": A}, policy=p)
        with self.assertRaises(BadPolicy):
            check_policy({**POLICY, "deletes": ["test"]})

    def test_git_folder(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("a.py", ".git/index", ".git/objects/ab/" + "c" * 38, ".git/refs/heads/main", "sub/.git/HOOKS/pre-push", ".git/CONFIG.WORKTREE", ".git/commondir", ".git/hidden.py", ".git/objects/hidden.py", "sub/.git/hidden.py", ".git/config", ".git/hooks/pre-commit", ".git/hooks/pre-commit.sample", ".git/info/exclude", ".git/description", ".gitignore",
                      "sub/.git/HEAD", "sub/.git/modules/m/hooks/post-checkout", "git/index"):
                os.makedirs(os.path.dirname(os.path.join(d, n)), exist_ok=True)
                with open(os.path.join(d, n), "w") as f:
                    f.write(n)
            self.assertEqual(sorted(snapshot(d)), sorted([".git/config", ".git/hooks/pre-commit", ".git/hooks/pre-commit.sample", ".git/info/exclude", ".git/description", "sub/.git/HOOKS/pre-push", ".git/CONFIG.WORKTREE", ".git/commondir",
                                                          ".git/hidden.py", ".git/objects/hidden.py", "sub/.git/hidden.py", ".gitignore", "a.py", "git/index", "sub/.git/modules/m/hooks/post-checkout"]))

    def test_text_that_nobody_can_see(self):
        r = copy.deepcopy(RECORD)
        r["steps"][0]["purpose"] = "\u200b"
        self.assertEqual(check(r, POLICY, BEFORE, AFTER).verdict, "CANNOT_TELL")
        self.assertEqual(check({**copy.deepcopy(RECORD), "agent": "\u2060"}, POLICY, BEFORE, AFTER).verdict, "CANNOT_TELL")

    def test_real_folder(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "src"))
            for n in ("src/ñ.py", "b.txt"):
                with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                    f.write(n)
            one = snapshot(d)
            self.assertEqual(sorted(one), ["b.txt", "src/ñ.py"])
            with open(os.path.join(d, "b.txt"), "a") as f:
                f.write("x")
            two = snapshot(d)
            self.assertEqual([k for k in one if one[k] != two[k]], ["b.txt"])
            self.assertEqual(json.loads(json.dumps(two)), two)
        with self.assertRaises(OSError):
            snapshot(d)


if __name__ == "__main__":
    unittest.main()
