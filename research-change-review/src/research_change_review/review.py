"""Joins the three parts. What each one answers is written in a chained record, and a person signs over the whole of it.

A review is a folder:
  inputs/            what was reviewed: record.json, policy.json, cases.json, rules.json; and context.json, if it was given
  chain.jsonl        the chained record
  decisions.jsonl    the signed decisions
  SHEET.md           one page for the person who decides; it is not touched again
  RESULT.md          written by `close`: the decision, or that something was altered
  *.txt and *.pdf    copies of those two pages to read, if they were asked for
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict

from ._parts import agent_step_record as steps
from ._parts import independent_change_check as cases_check
from ._parts import signed_lineage as lineage
from ._parts.agent_step_record.record import IN_RULES, OUT_OF_RULES
from ._parts.independent_change_check.check import NOT_REFUTED, REFUTED
from .context import check_context, look
from .copies import KINDS as KINDS_OF_COPY
from .copies import copies as copies_of
from .copies import write_copies
from .sheet import altered, sheet

ACCEPTABLE, NOT_ACCEPTABLE, CANNOT_TELL = "ACCEPTABLE", "NOT_ACCEPTABLE", "CANNOT_TELL"
KINDS = ["change", "step_check", "independent_check", "recommendation"]
INPUTS = ("record", "policy", "cases", "rules")


def _text(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True)       # the chain takes no decimals: they travel as text


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _write(path: str, text: str, mode: str = "x") -> None:
    with open(path, mode, encoding="utf-8", newline="\n") as f:
        f.write(text)


def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def rules_for(people: dict, decisions_needed: int = 1) -> dict:
    """The rules of this tool: the four entries are required, in this order. `people`: {id: {"name", "public_key"}}"""
    return lineage.check_rules({"name": "research-change-review/1", "required": KINDS, "optional": [], "decisions_needed": decisions_needed, "people": people})


def _photo(folder: str) -> str:
    return lineage.fingerprint(steps.snapshot(folder))


def _judge(data: dict, before: str, after: str, seconds: float):
    """The two checks and what follows from them: (photos, step check, independent check, unknown, recommendation)."""
    photos = steps.snapshot(before), steps.snapshot(after)
    one = steps.check(data["record"], data["policy"], *photos)
    two = cases_check.check(before, after, data["cases"], seconds)
    if photos != (steps.snapshot(before), steps.snapshot(after)):
        raise RuntimeError("the folders changed while they were being reviewed")
    agent = data["record"].get("agent") if isinstance(data["record"], dict) else None
    unknown = [] if agent == data["cases"]["change_author"] else ["the record and the cases do not name the same author of the change"]
    if one.verdict == OUT_OF_RULES or two.verdict == REFUTED:
        rec = NOT_ACCEPTABLE
    elif one.verdict == IN_RULES and two.verdict == NOT_REFUTED and not unknown:
        rec = ACCEPTABLE
    else:
        rec = CANNOT_TELL
    return photos, one, two, unknown, rec


def new_review(folder: str, before: str, after: str, record: str, policy: str, cases: str, rules: str, seconds: float = 20.0, language: str = "en",
               context: str | None = None, evidence: str | None = None, copies: bool = False) -> str:
    """`before` and `after` are folders; the others, JSON files. `folder` must not exist. Returns the recommendation.

    `context` (see context.py) says how the change came about; `evidence` is the folder of the files it names. It informs
    the person: it does not alter the recommendation. `copies` also writes the sheet as SHEET.txt and SHEET.pdf."""
    raw = {k: _read(p) for k, p in zip((*INPUTS, "context"), (record, policy, cases, rules, context)) if p is not None}
    data = {}
    for k, b in raw.items():
        try:
            data[k] = lineage.load_json(b.decode("utf-8"))
        except ValueError as e:
            if k != "record":                       # an unreadable record is a finding; the rest is an error of whoever reviews
                raise ValueError("%s: %s" % (k, e)) from None
            data[k] = "unreadable"
    if lineage.check_rules(data["rules"])["required"] != KINDS:
        raise ValueError("the rules do not require the four entries of this tool; use rules_for")
    cases_check.check_cases(data["cases"])
    steps.check_policy(data["policy"])
    known = look(data["context"], evidence) if context is not None else None
    photos, one, two, unknown, rec = _judge(data, before, after, seconds)

    chain = lineage.start(data["rules"])
    chain.append("change", {"before": lineage.fingerprint(photos[0]), "after": lineage.fingerprint(photos[1]), **{k: _sha(b) for k, b in raw.items()}, **({} if known is None else {"context_detail": _text(known)})})
    chain.append("step_check", {"verdict": one.verdict, "detail": _text(asdict(one))})
    chain.append("independent_check", {"verdict": two.verdict, "detail": _text(asdict(two))})
    chain.append("recommendation", {"verdict": rec, "unknown": unknown, "language": language})
    os.makedirs(os.path.join(folder, "inputs"))
    for k, b in raw.items():
        with open(os.path.join(folder, "inputs", k + ".json"), "xb") as f:
            f.write(b)
    _write(os.path.join(folder, "chain.jsonl"), chain.to_jsonl())
    _write(os.path.join(folder, "decisions.jsonl"), "")
    _write(os.path.join(folder, "SHEET.md"), sheet(read_review(folder), None, language))
    if copies:
        write_copies(os.path.join(folder, "SHEET.md"), language)
    return rec


def _load(folder: str):
    chain = lineage.Chain.from_jsonl(_read(os.path.join(folder, "chain.jsonl")).decode("utf-8"))
    ds = [lineage.load_json(x) for x in _read(os.path.join(folder, "decisions.jsonl")).decode("utf-8").split("\n") if x.strip()]
    return chain, lineage.load_json(_read(os.path.join(folder, "inputs", "rules.json")).decode("utf-8")), ds


def read_review(folder: str) -> dict:
    """What the chain says, ready to be shown. It does not verify anything: that is `close`."""
    chain, _, _ = _load(folder)
    by = {e["kind"]: e["data"] for e in chain.entries}
    record, known = _soft(folder, "record"), by["change"].get("context_detail")
    return {"recommendation": by["recommendation"]["verdict"], "unknown": by["recommendation"]["unknown"], "record": record,
            "steps": json.loads(by["step_check"]["detail"]), "tests": json.loads(by["independent_check"]["detail"]), "head": chain.head,
            "context": None if known is None else json.loads(known), "adapter": "adapter" in (_soft(folder, "cases") or {})}


def _soft(folder: str, k: str):
    try:
        return lineage.load_json(_read(os.path.join(folder, "inputs", k + ".json")).decode("utf-8"))
    except ValueError:
        return None


def _wrong(folder: str, chain, before: str | None, after: str | None) -> list[str]:
    """What is no longer as it was reviewed."""
    if [e["kind"] for e in chain.entries] != ["start", *KINDS]:
        return ["the chain does not have exactly the entries of a review"]
    said = chain.entries[1]["data"]
    wrong = ["inputs/%s.json is not the one reviewed" % k for k in (*INPUTS, *(["context"] if "context" in said else [])) if _sha(_read(os.path.join(folder, "inputs", k + ".json"))) != said.get(k)]
    if "context" not in said and os.path.exists(os.path.join(folder, "inputs", "context.json")):
        wrong.append("inputs/context.json was not part of the review")
    wrong += ["the code «%s» is not the one reviewed" % k for k, f in (("before", before), ("after", after)) if f is not None and _photo(f) != said.get(k)]
    try:
        page = sheet(read_review(folder), None, chain.entries[4]["data"]["language"])
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return wrong + ["the chain does not have the content of a review"]
    if _read(os.path.join(folder, "SHEET.md")) != page.encode("utf-8"):
        wrong.append("SHEET.md does not say what the chain says")
    for end, data in copies_of(page, "SHEET.md", chain.entries[4]["data"]["language"]).items():
        copy = os.path.join(folder, "SHEET" + end)
        if os.path.lexists(copy) and (not os.path.isfile(copy) or _read(copy) != data):
            wrong.append("SHEET%s does not say what the chain says" % end)
    return wrong


def head(folder: str) -> str:
    """The fingerprint of the review. Write it down when the review is made: whoever signs needs it from outside the folder."""
    return _load(folder)[0].head


def decide(folder: str, person: str, decision: str, reason: str, private_key: str, password: str, *, head: str, before: str, after: str, seconds: float = 20.0,
           evidence: str | None = None) -> dict:
    """The person signs `accept` or `reject` over the whole review. They may go against the recommendation: that is theirs to decide.

    `head` is the fingerprint noted when the review was made. Before signing, the review must still be that one, the sheet must
    say what the chain says, and the checks are run again: whoever can write in the folder could have prepared a false one."""
    chain, rules, _ = _load(folder)
    wrong = [] if chain.head == head else ["the review is not the one with that fingerprint"]
    wrong += _wrong(folder, chain, before, after)
    if not wrong:
        data = {k: _soft(folder, k) for k in INPUTS}
        data["record"] = "unreadable" if data["record"] is None else data["record"]
        _, one, two, _, rec = _judge(data, before, after, seconds)
        if "context" in chain.entries[1]["data"] and _text(look(check_context(_soft(folder, "context")), evidence)) != chain.entries[1]["data"].get("context_detail"):
            wrong.append("the files that back the context are not the ones reviewed")
        said = [e["data"].get("verdict") for e in chain.entries[2:]]
        if said != [one.verdict, two.verdict, rec]:
            wrong.append("the checks, run again, do not give what the chain says (%s; now %s)" % (", ".join(map(str, said)), ", ".join([one.verdict, two.verdict, rec])))
    if wrong:
        raise ValueError("not signed: " + "; ".join(wrong))
    d = lineage.decide(chain, rules, person, decision, reason, private_key, password)
    _write(os.path.join(folder, "decisions.jsonl"), _text(d) + "\n", "a")
    return d


def close(folder: str, rules_fingerprint: str | None = None, before: str | None = None, after: str | None = None, anchor: dict | None = None,
          language: str = "en", copies: bool = False):
    """Verifies everything again and writes RESULT.md. With the folders, also that the code is still the one reviewed.

    `copies` also writes RESULT.txt and RESULT.pdf. If they were already there they are written again, so that none stays behind."""
    chain, rules, ds = _load(folder)
    r = lineage.verify(chain, rules, ds, rules_fingerprint, anchor)
    wrong = _wrong(folder, chain, before, after)
    if wrong:
        r = lineage.Report("INVALID", wrong + r.reasons, r.decisions)
    r.limits += ["the code «%s» was not given: it was not checked that it is still the one reviewed" % k for k, f in (("before", before), ("after", after)) if f is None]
    page = altered(r.reasons, language) if r.result == "INVALID" else sheet(read_review(folder), r, language)
    _write(os.path.join(folder, "RESULT.md"), page, "w")
    if copies or any(os.path.exists(os.path.join(folder, "RESULT" + end)) for end in KINDS_OF_COPY):
        write_copies(os.path.join(folder, "RESULT.md"), language)
    return r
