import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from research_change_review import ACCEPTABLE, CANNOT_TELL, NOT_ACCEPTABLE, close, decide, head, new_review, read_review  # noqa: E402
from research_change_review import consult  # noqa: E402
from research_change_review._parts import agent_step_record as steps  # noqa: E402
from research_change_review._parts import signed_lineage as lineage  # noqa: E402
from research_change_review.context import look  # noqa: E402
from research_change_review.copies import copies, to_pdf, to_text, write_copies  # noqa: E402
from research_change_review.review import rules_for  # noqa: E402
from research_change_review.sheet import sheet  # noqa: E402

PW = "only-for-tests"
EX = os.path.join(ROOT, "examples", "effect_size")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        cls.key = os.path.join(cls.d, "k")
        lineage.new_key(cls.key, cls.key + ".pub", PW)
        with open(cls.key + ".pub", encoding="ascii") as f:
            cls.rules = rules_for({"ana": {"name": "Ana", "public_key": f.read()}})
        cls.pin = lineage.fingerprint(cls.rules)
        cls.n = 0
        cls.good, _ = cls.make(cls, "after_correct")
        cls.wrong, _ = cls.make(cls, "after")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def make(self, after, record=lambda r: r, cases=lambda c: c, context=None):
        type_ = self if isinstance(self, type) else type(self)
        type_.n += 1
        w = os.path.join(self.d, "w%d" % type_.n)
        os.makedirs(w)
        a, b = steps.snapshot(os.path.join(EX, "before")), steps.snapshot(os.path.join(EX, after))
        r = {"task": "t", "agent": "simulated agent", "steps": [
            {"n": 1, "tool": "edit", "target": "effect.py", "purpose": "p", "before": a["effect.py"], "after": b["effect.py"]},
            {"n": 2, "tool": "edit", "target": "test_effect.py", "purpose": "p", "before": None, "after": b["test_effect.py"]},
            {"n": 3, "tool": "run_tests", "target": "test_effect.py", "purpose": "p"}]}
        data = {"record": record(r), "policy": load(os.path.join(EX, "policy.json")), "cases": cases(load(os.path.join(EX, "cases.json"))), "rules": self.rules}
        for k, v in data.items():
            with open(os.path.join(w, k), "w", encoding="utf-8") as f:
                json.dump(v, f)
        out = os.path.join(w, "review")
        more = {}
        if context is not None:
            more = {"context": os.path.join(w, "context"), "evidence": os.path.join(w, "evidence")}
            os.makedirs(more["evidence"])
            with open(os.path.join(more["evidence"], "prompt.txt"), "w") as f:
                f.write("PRIVATE TEXT")
            with open(more["context"], "w", encoding="utf-8") as f:
                json.dump(context, f)
        return out, new_review(out, os.path.join(EX, "before"), os.path.join(EX, after), *[os.path.join(w, k) for k in data], **more)

    def copy_of(self, folder):
        type(self).n += 1
        c = os.path.join(self.d, "c%d" % self.n)
        shutil.copytree(folder, c)
        return c

    def end(self, f, **k):
        return close(f, k.pop("pin", self.pin), os.path.join(EX, "before"), k.pop("after", os.path.join(EX, "after_correct")), **k)

    def at(self, f, after="after_correct"):
        return {"head": head(f), "before": os.path.join(EX, "before"), "after": os.path.join(EX, after)}

    def forge(self, f, kinds=lambda out, e: None):
        """Whoever can write in the folder rebuilds everything so that it says yes. No key is needed for this."""
        with open(os.path.join(f, "chain.jsonl"), encoding="utf-8") as h:
            old, new = lineage.Chain.from_jsonl(h.read()), lineage.Chain()
        yes = {"step_check": "IN_RULES", "independent_check": "NOT_REFUTED", "recommendation": ACCEPTABLE}
        for e in old.entries:
            x = dict(e["data"])
            if e["kind"] in yes:
                x["verdict"] = yes[e["kind"]]
                if "detail" in x:
                    x["detail"] = json.dumps({**json.loads(x["detail"]), "verdict": x["verdict"], "problems": [], "counterexamples": []})
            kinds(new, e)
            new.append(e["kind"], x, e["time"])
        for n, t in (("chain.jsonl", new.to_jsonl()), ("SHEET.md", None)):
            with open(os.path.join(f, n), "w", encoding="utf-8", newline="\n") as h:
                h.write(sheet(read_review(f), None) if t is None else t)

    CONTEXT = {"model": {"says": "model-x", "evidence": None}, "instructions": {"says": "simplify", "evidence": "prompt.txt"},
               "assumptions": {"says": "same size", "evidence": "notes.txt"}, "discarded": None}

    def test_sheet_says_what_was_compared_and_removed(self):
        free = {"why": "the task was to simplify", "arguments": {"a": {"kind": "numbers"}, "b": {"kind": "numbers"}}}
        gone = [{"id": "x", "why": "the expected value is not the one of the reference"}]
        f, rec = self.make("after_correct", cases=lambda c: {**c, "unchanged": free, "excluded": gone})
        self.assertEqual(rec, ACCEPTABLE)
        for language, lines in (("en", ("not to give other results: 200 inputs *(measured)*", "removed before the check: 1 *(declared)*")),
                                ("es", ("no debía cambiar de resultados: 200 entradas *(medido)*", "retirados antes de la revisión: 1 *(declarado)*"))):
            for x in lines:
                self.assertIn(x, sheet(read_review(f), None, language))
        one = lambda c: {**c, "unchanged": free, "cases": [x for x in c["cases"] if x["id"] == "same size"]}      # a case that does not show the mistake
        self.assertEqual(self.make("after", cases=lambda c: {k: v for k, v in one(c).items() if k != "unchanged"})[1], ACCEPTABLE)
        f, rec = self.make("after", cases=one)
        self.assertEqual(rec, NOT_ACCEPTABLE)
        self.assertIn("unchanged", sheet(read_review(f), None))
        self.assertEqual(decide(f, "ana", "reject", "r", self.key, PW, **self.at(f, "after"))["decision"], "reject")      # run again, it gives the same

    def test_context(self):
        f, rec = self.make("after_correct", context=self.CONTEXT)
        self.assertEqual(rec, ACCEPTABLE)                                   # it informs; it does not decide
        states = {x["field"]: x["state"] for x in read_review(f)["context"]}
        self.assertEqual(states, {"model": "WITHOUT_FILE", "model_version": "MISSING", "instructions": "WITH_FILE", "assumptions": "FILE_NOT_FOUND",
                                  "constraints": "MISSING", "discarded": "MISSING"})
        text = ""
        for d, _, ns in os.walk(f):
            for n in ns:
                with open(os.path.join(d, n), encoding="utf-8") as h:
                    text += h.read()
        self.assertNotIn("PRIVATE TEXT", text)                              # the file is named, not copied
        self.assertIn("falta", sheet(read_review(f), None, "es"))
        v = read_review(f)
        self.assertIn("*(derived)*", sheet(v, None))
        self.assertIn("## Cómo se llegó al cambio *(declarado)*", sheet(v, None, "es"))
        v["context"][0].update(evidence="a\u202egnp.txt")
        self.assertNotIn("\u202e", sheet(v, None))
        self.assertIn("Nobody recorded", sheet(read_review(self.good), None))
        ev = os.path.join(os.path.dirname(f), "evidence")
        with open(os.path.join(ev, "empty.txt"), "w"):
            pass
        self.assertEqual(look({"model": {"says": "x", "evidence": "empty.txt"}}, ev)[0]["state"], "FILE_EMPTY")
        planted = self.copy_of(self.good)
        with open(os.path.join(planted, "inputs", "context.json"), "w") as h:
            h.write("{}")
        self.assertEqual(self.end(planted).result, "INVALID")
        with self.assertRaisesRegex(ValueError, "give the folder"):
            decide(f, "ana", "accept", "x", self.key, PW, **self.at(f))
        with open(os.path.join(ev, "prompt.txt"), "a") as h:
            h.write("!")
        with self.assertRaisesRegex(ValueError, "back the context"):
            decide(f, "ana", "accept", "x", self.key, PW, evidence=ev, **self.at(f))
        with open(os.path.join(ev, "prompt.txt"), "w") as h:
            h.write("PRIVATE TEXT")
        decide(f, "ana", "accept", "x", self.key, PW, evidence=ev, **self.at(f))
        self.assertEqual(self.end(f).result, "ACCEPTED")
        with open(os.path.join(f, "inputs", "context.json"), "a") as h:
            h.write(" ")
        self.assertEqual(self.end(f).result, "INVALID")

    def test_malformed_context(self):
        for bad in ({"score": None}, {"model": "x"}, {"model": {"says": " ", "evidence": None}}, {"model": {"says": "\u200b", "evidence": None}}, {"model": {"says": "x", "evidence": "../../secret"}}, []):
            with self.assertRaises(ValueError):
                self.make("after_correct", context=bad)

    def test_deleted_file_and_adapter_are_on_the_sheet(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            shutil.copytree(os.path.join(EX, "after_correct"), a)
            shutil.copytree(os.path.join(EX, "before"), b)
            one, two = steps.snapshot(a), steps.snapshot(b)
            rec = {"task": "t", "agent": "simulated agent", "steps": [
                {"n": 1, "tool": "edit", "target": "test_effect.py", "purpose": "tidy up", "before": one["test_effect.py"], "after": None},
                {"n": 2, "tool": "edit", "target": "effect.py", "purpose": "p", "before": one["effect.py"], "after": two["effect.py"]},
                {"n": 3, "tool": "run_tests", "target": "test_effect.py", "purpose": "p"}]}
            cases = {**load(os.path.join(EX, "cases.json")), "target": "case_adapter:go",
                     "adapter": {"module": "effect", "code": "from effect import cohen_d\ndef go(a, b):\n    return cohen_d(a, b)\n"}}
            data = {"record": rec, "policy": load(os.path.join(EX, "policy.json")), "cases": cases, "rules": self.rules}
            for k, v in data.items():
                with open(os.path.join(d, k), "w", encoding="utf-8") as f:
                    json.dump(v, f)
            out = os.path.join(d, "review")
            self.assertEqual(new_review(out, a, b, *[os.path.join(d, k) for k in data]), NOT_ACCEPTABLE)
            t = sheet(read_review(out), None, "es")
            self.assertIn("no puede borrar archivos, y borró test\\_effect.py", t)
            self.assertIn("**Archivos borrados:** test\\_effect.py", t)
            self.assertIn("adaptador", t)

    def test_forged_before_signing(self):
        noted, f = self.at(self.wrong, "after"), self.copy_of(self.wrong)
        self.forge(f)
        with self.assertRaisesRegex(ValueError, "not the one with that fingerprint"):
            decide(f, "ana", "accept", "x", self.key, PW, **noted)
        with self.assertRaisesRegex(ValueError, "run again"):                                # even if the person copied the false fingerprint
            decide(f, "ana", "accept", "x", self.key, PW, **self.at(f, "after"))
        f = self.copy_of(self.wrong)
        self.forge(f, lambda out, e: out.append("change", e["data"], "t") if e["kind"] == "change" else None)
        with self.assertRaisesRegex(ValueError, "exactly the entries"):
            decide(f, "ana", "accept", "x", self.key, PW, **self.at(f, "after"))
        f = self.copy_of(self.wrong)
        p = os.path.join(f, "SHEET.md")
        with open(p, encoding="utf-8") as h:
            t = h.read()
        with open(p, "w", encoding="utf-8", newline="\n") as h:
            h.write(t.replace("should not", "should"))
        with self.assertRaisesRegex(ValueError, "SHEET.md"):
            decide(f, "ana", "accept", "x", self.key, PW, **noted)

    def test_result_page(self):
        f = self.copy_of(self.good)
        decide(f, "ana", "accept", "one\u2028two", self.key, PW, **self.at(f))
        self.assertEqual(self.end(f).result, "ACCEPTED")
        self.assertEqual(self.end(f, after=os.path.join(EX, "after"), language="es").result, "INVALID")
        with open(os.path.join(f, "RESULT.md"), encoding="utf-8") as h:
            t = h.read()
        self.assertIn("alterada", t)
        self.assertNotIn("ceptado", t)
        self.assertTrue([x for x in close(f, self.pin).limits if "«before» was not given" in x])

    def test_a_reading_tool_cannot_write(self):
        def launder(r):
            r["steps"][1]["tool"] = "run_tests"
            return r
        self.assertEqual(self.make("after_correct", record=launder)[1], NOT_ACCEPTABLE)

    def test_good_change_and_yes(self):
        f = self.copy_of(self.good)
        self.assertEqual(read_review(f)["recommendation"], ACCEPTABLE)
        self.assertEqual(self.end(f).result, "INCOMPLETE")                 # a recommendation is not a decision
        decide(f, "ana", "accept", "I read it", self.key, PW, **self.at(f))
        self.assertEqual(self.end(f).result, "ACCEPTED")
        self.assertEqual(self.end(f, pin=None).result, "INCOMPLETE")
        self.assertEqual(self.end(f, after=os.path.join(EX, "after")).result, "INVALID")      # accepted one, delivered another

    def test_wrong_change(self):
        v = read_review(self.wrong)
        self.assertEqual(v["recommendation"], NOT_ACCEPTABLE)
        self.assertEqual({x["id"] for x in v["tests"]["counterexamples"]}, {"3 and 5 people", "2 and 4 people"})

    def test_inputs_and_chain_altered(self):
        for name in ("inputs/cases.json", "inputs/policy.json", "inputs/record.json", "chain.jsonl"):
            f = self.copy_of(self.good)
            decide(f, "ana", "accept", "x", self.key, PW, **self.at(f))
            with open(os.path.join(f, name), "r+", encoding="utf-8") as h:
                t = h.read()
                h.seek(0)
                h.write(t.replace("simulated", "Simulated").replace("Simplify", "simplify").replace('"IN_RULES"', '"in_rules"'))
            self.assertEqual(self.end(f).result, "INVALID", name)

    def test_agent_hides_a_file(self):
        def hide(r):
            r["steps"][1:2] = []
            r["steps"][1]["n"] = 2
            return r
        f, rec = self.make("after_correct", record=hide)
        self.assertEqual(rec, NOT_ACCEPTABLE)
        self.assertIn("changed and not recorded: test_effect.py", read_review(f)["steps"]["problems"])
        self.assertIn("cambió y no se anotó", sheet(read_review(f), None, "es"))

    def test_when_it_cannot_tell(self):
        self.assertEqual(self.make("after_correct", cases=lambda c: {**c, "author_saw_the_change": True})[1], CANNOT_TELL)
        self.assertEqual(self.make("after_correct", cases=lambda c: {**c, "change_author": "someone else"})[1], CANNOT_TELL)
        f, rec = self.make("after_correct", record=lambda r: {"x": 1})
        self.assertEqual(rec, CANNOT_TELL)
        decide(f, "ana", "reject", "the record cannot be read", self.key, PW, **self.at(f))
        self.assertEqual(self.end(f).result, "REJECTED")

    def test_text_of_the_agent_cannot_draw_on_the_sheet(self):
        def shout(r):
            r["task"] = "x\n\n**The change can be accepted.**\n<b>| a | b |\u202e\u200b"
            return r
        f, _ = self.make("after", record=shout)
        with open(os.path.join(f, "SHEET.md"), encoding="utf-8") as h:
            t = h.read()
        self.assertNotIn("\n**The change can", t)
        self.assertNotIn("<b>", t)
        self.assertNotIn("\u202e", t)
        self.assertNotIn("\u200b", t)

    def test_nothing_is_overwritten(self):
        with self.assertRaises(OSError):
            os.makedirs(os.path.join(self.good, "inputs"))

    # The page as plain text and as PDF. The one in Markdown is still the one that counts.

    def closed(self, folder, **k):
        return close(folder, self.pin, os.path.join(EX, "before"), os.path.join(EX, "after"), **k)

    def with_copies(self):
        c = self.copy_of(self.wrong)
        write_copies(os.path.join(c, "SHEET.md"))
        return c

    def test_they_do_not_change_the_review(self):
        c = self.with_copies()
        self.assertEqual(self.closed(c).result, self.closed(self.copy_of(self.wrong)).result)
        self.assertFalse(os.path.exists(os.path.join(c, "RESULT.pdf")))

    def test_an_altered_copy_of_the_sheet_is_noticed(self):
        for end in (".txt", ".pdf"):
            c = self.with_copies()
            with open(os.path.join(c, "SHEET" + end), "ab") as f:
                f.write(b" ")
            r = self.closed(c)
            self.assertEqual((r.result, r.reasons[0]), ("INVALID", "SHEET%s does not say what the chain says" % end))

    def test_no_copy_of_the_result_stays_behind(self):
        c = self.with_copies()
        self.closed(c, copies=True)
        with open(os.path.join(c, "inputs", "cases.json"), "ab") as f:
            f.write(b" ")
        self.assertEqual(self.closed(c).result, "INVALID")
        with open(os.path.join(c, "RESULT.txt"), encoding="utf-8") as f:
            self.assertIn("altered", f.read())

    def test_the_pdf_is_well_formed_and_always_the_same(self):
        page = "# Title\n\n" + "\n".join("- line %d with some words to fill the page **bold** and `code`" % i for i in range(150)) + "\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
        pdf = to_pdf(page, "note", "es")
        self.assertEqual(pdf, to_pdf(page, "note", "es"))
        self.assertGreater(pdf.count(b"/Type /Page "), 2)
        start = int(pdf.rsplit(b"startxref\n", 1)[1].split()[0])
        places = [int(x[:10]) for x in pdf[start:].split(b"\n") if x.endswith(b" 00000 n ")]
        for i, at in enumerate(places):
            self.assertTrue(pdf[at:].startswith(b"%d 0 obj\n" % (i + 1)))
        for stream in pdf.split(b"/Length ")[1:]:
            n, rest = stream.split(b" >>\nstream\n", 1)
            self.assertTrue(rest[int(n):].startswith(b"\nendstream"))

    def test_text_from_the_agent_cannot_give_orders_to_the_pdf(self):
        hostile = ") Tj ET /JavaScript (app.alert(1)) endstream endobj " + "x" * 400 + " \u03b1"
        txt, pdf = copies("# t\n\n- %s\n" % hostile, "SHEET.md").values()
        for word in (b"JavaScript", b"app.alert"):
            self.assertNotIn(word, pdf)
        self.assertEqual((pdf.count(b"endobj"), pdf.count(b"endstream")), (9, 1))
        self.assertIn(b"[U+03B1]".hex().encode(), pdf)
        self.assertIn("\u03b1", txt.decode("utf-8"))

    def test_the_text_keeps_every_word_of_the_page(self):
        with open(os.path.join(self.wrong, "SHEET.md"), encoding="utf-8") as f:
            page = f.read()
        words = [w for w in "".join(c if c.isalnum() else " " for c in page).split()]
        shown = "".join(c if c.isalnum() else " " for c in to_text(page)).split()
        self.assertEqual(sorted(words), sorted(shown))


class Parts(unittest.TestCase):
    def test_parts_are_the_ones_written_down(self):
        base = os.path.join(ROOT, "src", "research_change_review", "_parts")
        want = load(os.path.join(base, "PARTS.json"))
        have = {}
        for d in ("agent_step_record", "signed_lineage", "independent_change_check"):
            for n in os.listdir(os.path.join(base, d)):
                if n.endswith(".py"):
                    with open(os.path.join(base, d, n), "rb") as f:
                        have[d + "/" + n] = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(have, want)


class Rate:
    def costo(self, hit, miss, out, write=0):
        from decimal import Decimal
        return Decimal(miss + out) / 1000000


class Client:
    def cabeceras(self, key):
        return {"k": key}

    def cuerpo(self, model, texts, n, extra):
        return {"model": model, "t": texts, "n": n}

    def texto_respuesta(self, d):
        return d["text"]

    def normalizar(self, u):
        return SimpleNamespace(evaluable=u is not None, acierto=0, fallo=100, salida=50, escritura=0)


class Consult(unittest.TestCase):
    GOOD = {"model": "m-20260101", "stop_reason": "end_turn", "text": "hello", "usage": {}}

    def go(self, answer, status=200, cap="1"):
        budget = consult.Budget(cap)

        def out(url, headers, body, seconds):
            if isinstance(answer, Exception):
                raise answer
            return status, json.dumps(answer).encode()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.txt")
            r = consult.ask(Client(), Rate(), "u", "m", "question", "SECRET", out, budget, p)
            self.assertNotIn("SECRET", json.dumps(r))
            self.assertGreater(budget.spent, 0)
            if r["usable"]:
                with open(p, encoding="utf-8") as f:
                    self.assertEqual(f.read(), "hello")
        return r

    def test_good(self):
        self.assertTrue(self.go(self.GOOD)["usable"])

    def test_not_usable(self):
        for change, why in (({"text": " "}, "without text"), ({"stop_reason": "max_tokens"}, "cut"), ({"usage": None}, "consumption"),
                            ({"model": "other"}, "another model"), ({"model": "m2"}, "another model")):
            r = self.go({**copy.deepcopy(self.GOOD), **change})
            self.assertFalse(r["usable"])
            self.assertIn(why, r["reason"])
        for bad in ({}, [1], None, OSError("SECRET")):
            self.assertFalse(self.go(bad)["usable"])
        self.assertFalse(self.go(self.GOOD, 500)["usable"])

    def test_busy(self):
        for tries, usable, asked in ((1, False, 1), (3, True, 3)):
            n, budget = [0], consult.Budget("1")

            def out(url, headers, body, seconds):
                n[0] += 1
                return (529, b"{}") if n[0] < 3 else (200, json.dumps(self.GOOD).encode())
            with tempfile.TemporaryDirectory() as d:
                r = consult.ask(Client(), Rate(), "u", "m", "question", "SECRET", out, budget, os.path.join(d, "a.txt"), tries=tries, wait=0)
            self.assertEqual((r["usable"], n[0], r["status"]), (usable, asked, 200 if usable else 529))
        self.assertEqual(self.go(self.GOOD, 401)["status"], 401)

    def test_cap(self):
        with self.assertRaises(PermissionError):
            self.go(self.GOOD, cap="0.000001")
        for bad in ("0", "-1", "NaN"):
            with self.assertRaises(ValueError):
                consult.Budget(bad)


if __name__ == "__main__":
    unittest.main()
