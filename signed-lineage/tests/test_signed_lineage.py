import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import signed_lineage as L  # noqa: E402
from signed_lineage import chain as C, sign as S  # noqa: E402

PW = "only-for-tests"


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.keys = {}
        for n in ("ana", "luis", "agent"):
            priv, pub = (os.path.join(cls.tmp.name, n + x) for x in (".key", ".pub"))
            L.new_key(priv, pub, PW)
            with open(pub, encoding="ascii") as f:
                cls.keys[n] = (priv, f.read())
        cls.rules = {"name": "r", "required": ["change", "check"], "optional": ["note"], "decisions_needed": 1,
                     "people": {"ana": {"name": "Ana", "public_key": cls.keys["ana"][1]}}}
        cls.fp = L.fingerprint(cls.rules)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def chain(self, kinds=("change", "check"), rules=None):
        c = L.start(rules or self.rules)
        for k in kinds:
            c.append(k, {"v": k}, time="t")
        return c

    def dec(self, c, person="ana", decision="accept", key=None, rules=None):
        return L.decide(c, rules or self.rules, person, decision, "because", self.keys[key or person][0], PW)

    def ver(self, c, ds=(), **k):
        k.setdefault("rules_fingerprint", self.fp)
        return L.verify(c, k.pop("rules", self.rules), list(ds), **k).result


def lines(c):
    return [json.loads(x) for x in c.to_jsonl().splitlines()]


def read(ls):
    return L.Chain.from_jsonl("\n".join(json.dumps(x) for x in ls))


def rebuilt(ls):
    prev = C.FIRST
    for i, e in enumerate(ls):
        e["i"], e["prev"] = i, prev
        e["hash"] = L.fingerprint({k: e[k] for k in C.FIELDS})
        prev = e["hash"]
    return read(ls)


class Works(Base):
    def test_accepted(self):
        c = self.chain()
        self.assertEqual(self.ver(c, [self.dec(c)]), "ACCEPTED")

    def test_a_no_is_a_no(self):
        c = self.chain()
        self.assertEqual(self.ver(c, [self.dec(c, decision="reject")]), "REJECTED")

    def test_same_result_after_writing_and_reading(self):
        c = self.chain()
        d = json.loads(json.dumps(self.dec(c)))
        self.assertEqual(self.ver(L.Chain.from_jsonl(c.to_jsonl()), [d]), "ACCEPTED")

    def test_two_people(self):
        r = copy.deepcopy(self.rules)
        r["people"]["luis"] = {"name": "Luis", "public_key": self.keys["luis"][1]}
        r["decisions_needed"] = 2
        c, fp = self.chain(rules=r), L.fingerprint(r)
        a = self.dec(c, rules=r)
        self.assertEqual(self.ver(c, [a, a], rules=r, rules_fingerprint=fp), "INCOMPLETE")
        b = self.dec(c, "luis", rules=r)
        self.assertEqual(self.ver(c, [a, b], rules=r, rules_fingerprint=fp), "ACCEPTED")
        no = self.dec(c, "luis", "reject", rules=r)
        self.assertEqual(self.ver(c, [a, no], rules=r, rules_fingerprint=fp), "REJECTED")


class Missing(Base):
    """What the first version of this structure let through: a step that never happened."""
    def test_no_decision(self):
        self.assertEqual(self.ver(self.chain()), "INCOMPLETE")

    def test_a_required_step_never_happened(self):
        c = self.chain(["change"])
        self.assertEqual(self.ver(c, [self.dec(c)]), "INCOMPLETE")

    def test_only_the_start(self):
        c = self.chain([])
        self.assertEqual(self.ver(c, [self.dec(c)]), "INCOMPLETE")

    def test_checked_before_the_last_change(self):
        c = self.chain(["change", "check", "change"])
        self.assertEqual(self.ver(c, [self.dec(c)]), "INCOMPLETE")

    def test_something_was_added_after_the_decision(self):
        c = self.chain()
        d = self.dec(c)
        c.append("note", {})
        self.assertEqual(self.ver(c, [d]), "INCOMPLETE")

    def test_rules_not_pinned(self):
        c = self.chain()
        self.assertEqual(self.ver(c, [self.dec(c)], rules_fingerprint=None), "INCOMPLETE")


class Altered(Base):
    def test_changed_removed_moved(self):
        c = self.chain()
        d = self.dec(c)
        a, b, m = lines(c), lines(c), lines(c)
        a[1]["data"]["v"] = "other"
        del b[1]
        m[1], m[2] = m[2], m[1]
        for x in (a, b, m):
            self.assertEqual(self.ver(read(x), [d]), "INVALID")

    def test_whole_chain_rebuilt(self):
        c = self.chain()
        d, anchor, x = self.dec(c), c.anchor(), lines(c)
        x[1]["data"]["v"] = "other"
        new = rebuilt(x)
        self.assertIsNone(new.problem())                                  # the chain alone does not notice
        self.assertEqual(self.ver(new, [d]), "INVALID")                    # the signature does
        self.assertEqual(self.ver(new, anchor=anchor), "INVALID")          # and so does the anchor

    def test_last_entry_removed(self):
        c = self.chain(["change", "check", "note"])
        self.assertEqual(self.ver(read(lines(c)[:-1]), [self.dec(c)]), "INVALID")
        self.assertEqual(self.ver(read(lines(c)[:-1]), anchor=c.anchor()), "INVALID")

    def test_the_agent_signs_for_the_person(self):
        c = self.chain()
        with self.assertRaises(ValueError):
            self.dec(c, key="agent")
        d = self.dec(c)
        d["signature"] = S.sign(b"x", self.keys["agent"][0], PW)
        self.assertEqual(self.ver(c, [d]), "INVALID")

    def test_decision_edited_after_signing(self):
        c = self.chain()
        for k, v in (("decision", "accept"), ("reason", "another"), ("person", "agent"), ("signature", 7), ("length", "3")):
            d = self.dec(c, decision="reject")
            d[k] = v
            self.assertEqual(self.ver(c, [d]), "INVALID", k)

    def test_decision_from_another_chain(self):
        c = self.chain(["change", "note", "check"])
        self.assertEqual(self.ver(self.chain(), [self.dec(c)]), "INVALID")

    def test_opposite_decisions(self):
        c = self.chain()
        self.assertEqual(self.ver(c, [self.dec(c), self.dec(c, decision="reject")]), "INVALID")

    def test_the_agent_adds_its_key_to_the_rules(self):
        r = copy.deepcopy(self.rules)
        r["people"]["agent"] = {"name": "x", "public_key": self.keys["agent"][1]}
        c = self.chain(rules=r)
        d = self.dec(c, "agent", rules=r)
        self.assertEqual(self.ver(c, [d], rules=r), "INVALID")                          # pinned rules: noticed
        self.assertEqual(self.ver(c, [d], rules=r, rules_fingerprint=None), "INCOMPLETE")  # not pinned: never accepted

    def test_unknown_kind(self):
        c = self.chain(["change", "delete", "check"])
        self.assertEqual(self.ver(c, [self.dec(c)]), "INVALID")

    def test_strange_lines(self):
        good = self.chain().to_jsonl().splitlines()[0]
        for bad in (good.replace('"i":0', '"i":0,"i":0'), good.replace('"i":0', '"i":0,"x":1'), good.replace('"i":0', '"i":NaN'), "[]", "{", good.replace('"i":0', '"i":true')):
            with self.assertRaises(ValueError):
                L.Chain.from_jsonl(bad)

    def test_entries_cannot_be_edited_in_place(self):
        c = self.chain()
        c.entries[1]["data"]["v"] = "other"
        self.assertEqual(c.entries[1]["data"]["v"], "change")


class Keys(Base):
    def test_password(self):
        priv = self.keys["ana"][0]
        with self.assertRaises(S.SignError):
            S.sign(b"x", priv, "wrong-password")
        with self.assertRaises(S.SignError):
            L.new_key(priv + "2", priv + "3", "short")
        with open(priv, "rb") as f:
            self.assertIn(b"ENCRYPTED", f.readline())

    def test_never_overwrites(self):
        with self.assertRaises(FileExistsError):
            L.new_key(self.keys["ana"][0], os.path.join(self.tmp.name, "n.pub"), PW)

    def test_rfc8032_vector(self):
        """RFC 8032, 7.1, test 2: the signature is the published one, not one of ours."""
        pub = bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
        sig = bytes.fromhex("92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")
        import base64
        pem = "-----BEGIN PUBLIC KEY-----\n%s\n-----END PUBLIC KEY-----\n" % base64.b64encode(S._DER + pub).decode()
        self.assertTrue(S.check(b"\x72", base64.b64encode(sig).decode(), pem))
        self.assertFalse(S.check(b"\x73", base64.b64encode(sig).decode(), pem))

    def test_without_openssl_it_cannot_tell(self):
        c = self.chain()
        d = self.dec(c)
        old = S.find_openssl

        def none():
            raise S.NoOpenSSL("none")
        S.find_openssl = none
        try:
            self.assertEqual(self.ver(c, [d]), "CANNOT_TELL")
        finally:
            S.find_openssl = old


class Values(unittest.TestCase):
    def test_what_is_not_allowed(self):
        for bad in (1.0, float("nan"), {1: 2}, "\ud800", 2 ** 60, {1, 2}, object()):
            with self.assertRaises((TypeError, ValueError)):
                L.canonical(bad)

    def test_order_does_not_matter_and_types_do(self):
        self.assertEqual(L.fingerprint({"a": 1, "b": 2}), L.fingerprint({"b": 2, "a": 1}))
        self.assertEqual(len({L.fingerprint(x) for x in (1, True, "1", None, [1], [])}), 6)


class OpenSSLVersion(unittest.TestCase):
    """A warning about the version, never a block. The version is given by hand; nothing is installed."""

    def report(self, version, windows=True):
        return S.openssl_report("en", windows, "OpenSSL %s 1 Jan 2026" % version)[1:]

    def test_an_older_version_is_warned(self):
        for v, ref in (("3.5.9", "3.5.10"), ("4.0.3", "4.0.4"), ("4.1.0", "4.1.1")):
            (w,) = self.report(v)
            self.assertIn("older than " + ref, w)

    def test_the_reference_version_and_later_ones_are_not(self):
        for v in ("3.5.10", "3.5.11", "4.0.4", "4.1.1"):
            self.assertEqual(self.report(v), [])

    def test_a_branch_that_is_not_listed_is_warned(self):
        for v in ("3.0.13", "3.6.0", "5.0.0", "unreadable"):
            (w,) = self.report(v)
            self.assertIn("not among", w)

    def test_outside_windows_it_only_reminds(self):
        self.assertEqual(self.report("3.0.13", windows=False), ["Keep your system up to date."])


if __name__ == "__main__":
    unittest.main()
