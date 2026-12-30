"""The separate verifier: reads the chain, the rules and the signed decisions, and never trusts what the chain says of itself.

Results:
  ACCEPTED     the chain holds, nothing required is missing, and the people required signed "accept" over the whole of it
  REJECTED     the same, but a person with authority signed "reject"
  INCOMPLETE   something required is missing: a step, a decision, or the fingerprint of the rules known from outside
  INVALID      something was altered, or does not belong
  CANNOT_TELL  signatures could not be checked here (no OpenSSL 3)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import sign as _sign
from .chain import Chain, canonical, fingerprint, is_sha256

DOMAIN = "signed-lineage/decision/v1"
DECISIONS = ("accept", "reject")
_SIGNED = ("person", "decision", "reason", "length", "head", "rules")


class BadRules(ValueError):
    pass


def check_rules(r: Any) -> dict:
    """{"name", "required": [kinds, in order], "optional": [kinds], "decisions_needed": n, "people": {id: {"name", "public_key"}}}"""
    if not isinstance(r, dict) or set(r) != {"name", "required", "optional", "decisions_needed", "people"}:
        raise BadRules("the rules must have exactly: name, required, optional, decisions_needed, people")
    for k in ("required", "optional"):
        if not isinstance(r[k], list) or not all(isinstance(x, str) and x for x in r[k]):
            raise BadRules(k + " must be a list of texts")
    kinds = r["required"] + r["optional"]
    if not r["required"] or len(set(kinds)) != len(kinds) or "start" in kinds:
        raise BadRules("required cannot be empty, kinds cannot repeat, and «start» is reserved")
    if not isinstance(r["name"], str) or not r["name"] or not isinstance(r["people"], dict):
        raise BadRules("name must be text and people an object")
    keys = set()
    for pid, p in r["people"].items():
        if not pid or not isinstance(p, dict) or set(p) != {"name", "public_key"} or not isinstance(p["name"], str):
            raise BadRules("each person needs exactly: name, public_key")
        try:
            keys.add(_sign.key_fingerprint(p["public_key"]))
        except _sign.SignError as e:
            raise BadRules("%s: %s" % (pid, e)) from None
    if len(keys) != len(r["people"]):
        raise BadRules("two people share the same key")
    n = r["decisions_needed"]
    if type(n) is not int or not 1 <= n <= len(keys):
        raise BadRules("decisions_needed must be between 1 and the number of people")
    return r


def start(rules: dict) -> Chain:
    """A new chain, tied to these rules."""
    c = Chain()
    c.append("start", {"rules": fingerprint(check_rules(rules))})
    return c


def _message(d: dict) -> bytes:
    return canonical({"domain": DOMAIN, **{k: d[k] for k in _SIGNED}})


def decide(chain: Chain, rules: dict, person: str, decision: str, reason: str, private_path: str, password: str) -> dict:
    """A person signs their decision over the whole chain as it stands now."""
    check_rules(rules)
    if person not in rules["people"]:
        raise ValueError("that person is not in the rules")
    if decision not in DECISIONS or not isinstance(reason, str) or not reason.strip():
        raise ValueError("the decision must be accept or reject, with a reason")
    if chain.problem() or not len(chain):
        raise ValueError("the chain does not hold; it is not signed")
    d = {"person": person, "decision": decision, "reason": reason, "rules": fingerprint(rules), **chain.anchor()}
    d["signature"] = _sign.sign(_message(d), private_path, password)
    if not _sign.check(_message(d), d["signature"], rules["people"][person]["public_key"]):
        raise ValueError("that key is not the one registered for " + person)
    return d


@dataclass
class Report:
    result: str
    reasons: list[str] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)       # the ones that count
    limits: list[str] = field(default_factory=lambda: [
        "a decision removed from the file is not noticed here: keep a copy of the decisions somewhere else",
        "a signature shows which key decided, not that what was recorded is true",
        "times are declared by whoever wrote the entry; they are not independent evidence"])

    @property
    def accepted(self) -> bool:
        return self.result == "ACCEPTED"


def verify(chain: Chain, rules: dict, decisions: list[dict] = (), rules_fingerprint: str | None = None,
           anchor: dict | None = None) -> Report:
    """`rules_fingerprint` must reach the verifier by another way (not from the same folder): whoever can change the rules
    could otherwise add their own key."""
    try:
        fp = fingerprint(check_rules(rules))
    except (BadRules, TypeError, ValueError) as e:
        return Report("INVALID", ["rules: %s" % e])
    if rules_fingerprint is not None and rules_fingerprint != fp:
        return Report("INVALID", ["the rules are not the ones expected"])
    p = chain.problem(anchor)
    if p:
        return Report("INVALID", [p])
    es = chain.entries
    if not es or es[0]["kind"] != "start" or es[0]["data"] != {"rules": fp}:
        return Report("INVALID", ["the chain was not started under these rules"])
    known = set(rules["required"]) | set(rules["optional"])
    odd = [e for e in es[1:] if e["kind"] not in known]
    if odd:
        return Report("INVALID", ["entry %d: kind not foreseen in the rules (%s)" % (e["i"], e["kind"]) for e in odd])

    missing, last = [], 0
    if rules_fingerprint is None:
        missing.append("the fingerprint of the rules was not given: it is not known whether these are the agreed rules")
    for kind in rules["required"]:
        where = [e["i"] for e in es if e["kind"] == kind]
        if not where:
            missing.append("missing: " + kind)
        elif where[-1] < last:
            missing.append("%s is older than what came before it: it must be done again" % kind)
        else:
            last = where[-1]

    good: dict[str, dict] = {}
    for n, d in enumerate(decisions):
        if not isinstance(d, dict) or set(d) != set(_SIGNED) | {"signature"}:
            return Report("INVALID", ["decision %d: malformed" % n])
        who = rules["people"].get(d["person"]) if isinstance(d["person"], str) else None
        if who is None:
            return Report("INVALID", ["decision %d: signed by someone who is not in the rules" % n])
        try:
            ok = d["decision"] in DECISIONS and is_sha256(d["head"]) and d["rules"] == fp and _sign.check(_message(d), d["signature"], who["public_key"])
        except _sign.NoOpenSSL as e:
            return Report("CANNOT_TELL", [str(e)])
        except (TypeError, ValueError):
            ok = False
        if not ok:
            return Report("INVALID", ["decision %d: the signature of %s does not hold" % (n, d["person"])])
        p = chain.problem({"length": d["length"], "head": d["head"]})
        if p:
            return Report("INVALID", ["decision of %s: %s" % (d["person"], p)])
        if d["length"] != len(chain):
            missing.append("%s decided before the last entry: the decision does not cover it" % d["person"])
        elif good.setdefault(d["person"], d)["decision"] != d["decision"]:
            return Report("INVALID", ["%s signed two opposite decisions" % d["person"]])
    counted = list(good.values())
    if missing:
        return Report("INCOMPLETE", missing, counted)
    if any(d["decision"] == "reject" for d in counted):
        return Report("REJECTED", ["%s: %s" % (d["person"], d["reason"]) for d in counted if d["decision"] == "reject"], counted)
    if len(counted) < rules["decisions_needed"]:
        return Report("INCOMPLETE", ["signed decisions: %d of %d" % (len(counted), rules["decisions_needed"])], counted)
    return Report("ACCEPTED", [], counted)
