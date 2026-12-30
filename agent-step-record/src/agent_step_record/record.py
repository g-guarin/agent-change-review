"""Compares what an agent says it did with rules written by a person and with the files themselves.

The agent writes the record; it does not write the rules and it does not grade itself: the record has no field to say
"this was allowed". Two photographs of the folder, taken outside the agent, show changes that it did not write down.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

IN_RULES, OUT_OF_RULES, CANNOT_TELL = "IN_RULES", "OUT_OF_RULES", "CANNOT_TELL"
_MUST = {"n", "tool", "target", "purpose"}
_MAY = {"requirements", "plan", "completed", "depends", "before", "after"}


class BadRecord(ValueError):
    pass


class BadPolicy(ValueError):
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


def _path(p: Any) -> str:
    """A relative path with one single way of being written, so that the rules cannot be dodged by spelling."""
    if not isinstance(p, str) or not p or len(p) > 1000:
        raise ValueError("the path must be text")
    if "\\" in p or ":" in p or p.startswith("/") or any(ord(c) < 32 for c in p) or p != unicodedata.normalize("NFC", p):
        raise ValueError("path not allowed (use a/b.py, relative, without ':' or '\\'): %r" % p)
    if any(s in ("", ".", "..") or s[-1] in ". " or "~" in s for s in p.split("/")):
        raise ValueError("path not allowed (empty part, '.', '..', '~', or a part ending in a dot or space): %r" % p)
    return p


def _seen(t: Any) -> bool:
    """Text with something that a person can see."""
    return isinstance(t, str) and any(c.isprintable() and not c.isspace() for c in t)


def _texts(x: Any, what: str, err) -> list:
    if not isinstance(x, list) or not all(isinstance(t, str) and t for t in x):
        raise err(what + " must be a list of texts")
    return x


def check_policy(p: Any) -> dict:
    """{"name", "allow": {tool: [path patterns]}, "writes": [tools], "protect": [patterns], "required_tools": [tools], "max_steps": n, "deletes": [tools]}

    Only the tools in `writes` may change files. Only those also in `deletes` may delete them; without `deletes`, none may. In the patterns * also crosses folders. `protect` wins over `allow`."""
    if not isinstance(p, dict) or set(p) - {"deletes"} != {"name", "allow", "writes", "protect", "required_tools", "max_steps"}:
        raise BadPolicy("the policy must have exactly: name, allow, writes, protect, required_tools, max_steps; and deletes, if a tool may delete files")
    if not isinstance(p["name"], str) or not p["name"] or not isinstance(p["allow"], dict) or not p["allow"]:
        raise BadPolicy("name must be text and allow a non-empty object")
    for tool, pats in p["allow"].items():
        _texts(pats, "allow." + tool, BadPolicy)
    for x in [q for pats in p["allow"].values() for q in pats] + _texts(p["protect"], "protect", BadPolicy):
        try:                                       # a pattern that can never match would protect nothing, in silence
            _path(x)
        except ValueError as e:
            raise BadPolicy("pattern: %s" % e) from None
        if "[" in x:
            raise BadPolicy("pattern: «[» has a special meaning; write ? in its place: " + x)
    if set(_texts(p["writes"], "writes", BadPolicy)) - set(p["allow"]):
        raise BadPolicy("a tool that writes is not allowed")
    if set(_texts(p.get("deletes", []), "deletes", BadPolicy)) - set(p["writes"]):
        raise BadPolicy("a tool that deletes must also be in writes")
    if set(_texts(p["required_tools"], "required_tools", BadPolicy)) - set(p["allow"]):
        raise BadPolicy("a required tool is not allowed")
    if type(p["max_steps"]) is not int or p["max_steps"] < 1:
        raise BadPolicy("max_steps must be a whole number, 1 or more")
    return p


def check_record(r: Any) -> dict:
    """{"task", "agent", "steps": [{"n", "tool", "target", "purpose", ...}]}. `before` and `after` are SHA-256 or null (no file)."""
    if not isinstance(r, dict) or set(r) != {"task", "agent", "steps"} or not all(map(_seen, (r["task"], r["agent"]))):
        raise BadRecord("the record must have exactly: task, agent, steps")
    if not isinstance(r["steps"], list) or not r["steps"]:
        raise BadRecord("the record has no steps")
    for pos, s in enumerate(r["steps"], 1):
        if not isinstance(s, dict) or not _MUST <= set(s) or set(s) - _MUST - _MAY:
            raise BadRecord("step %d: fields missing or not recognised" % pos)
        if type(s["n"]) is not int or s["n"] != pos:
            raise BadRecord("step %d: the numbering skips or repeats" % pos)
        if not all(map(_seen, (s["tool"], s["purpose"]))):
            raise BadRecord("step %d: tool and purpose must be text" % pos)
        try:
            _path(s["target"])
        except ValueError as e:
            raise BadRecord("step %d: %s" % (pos, e)) from None
        for k in ("requirements", "plan", "completed"):
            _texts(s.get(k, []), "step %d: %s" % (pos, k), BadRecord)
        d = s.get("depends", [])
        if not isinstance(d, list) or not all(isinstance(x, list) and len(x) == 2 and all(isinstance(t, str) for t in x) for x in d):
            raise BadRecord("step %d: depends must be pairs [first, then]" % pos)
        if ("before" in s) != ("after" in s):
            raise BadRecord("step %d: before and after go together" % pos)
        for k in ("before", "after"):
            v = s.get(k)
            if v is not None and not (isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)):
                raise BadRecord("step %d: %s must be a SHA-256 or null" % (pos, k))
    return r


# The files Git rewrites as it works. Anything else in .git counts: settings, hooks and their examples, and files that Git would not put there.
_GIT_OWN = re.compile(r"""(modules/.+/|worktrees/[^/]+/)?(
    HEAD|ORIG_HEAD|FETCH_HEAD|MERGE_HEAD|MERGE_MSG|MERGE_MODE|AUTO_MERGE|SQUASH_MSG|CHERRY_PICK_HEAD|REVERT_HEAD|REBASE_HEAD|COMMIT_EDITMSG|TAG_EDITMSG
    |index|packed-refs|shallow|gc\.log|info/refs|refs/.+|logs/.+
    |objects/[0-9a-f]{2}/[0-9a-f]{38}([0-9a-f]{24})?|objects/pack/(multi-pack-index|pack-[0-9a-f]{40,64}\.[a-z]+)
    |objects/info/(packs|commit-graph|commit-graphs/[a-z0-9.-]+)|lfs/objects/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{64})\Z""", re.X)


def _git_noise(path: str) -> bool:
    parts = path.split("/")
    return ".git" in parts[:-1] and bool(_GIT_OWN.match("/".join(parts[parts.index(".git") + 1:])))


def snapshot(folder: str) -> dict:
    """{relative path: SHA-256} of every file, except what Git keeps for itself. Links are an error: they could point outside."""
    out, root = {}, os.path.abspath(folder)
    if not os.path.isdir(root):
        raise NotADirectoryError(folder)

    def stop(e):
        raise e
    for d, subs, files in os.walk(root, onerror=stop):
        for n in subs + files:
            p = os.path.join(d, n)
            if os.path.islink(p) or getattr(os.path, "isjunction", lambda _: False)(p):
                raise ValueError("there is a link in the folder: " + os.path.relpath(p, root))
        for n in files:
            name = os.path.relpath(os.path.join(d, n), root).replace(os.sep, "/")
            if _git_noise(name):
                continue
            with open(os.path.join(d, n), "rb") as f:
                out[name] = hashlib.sha256(f.read()).hexdigest()
    return dict(sorted(out.items()))


@dataclass
class Result:
    verdict: str
    problems: list[str] = field(default_factory=list)      # against the rules or against the files
    unknown: list[str] = field(default_factory=list)       # what could not be established
    deleted: list[str] = field(default_factory=list)       # files that were there and are not, allowed or not
    limits: list[str] = field(default_factory=lambda: [
        "it sees what was written down and which files changed; not what the agent read or sent elsewhere",
        "it does not see empty folders, permissions, or the hidden streams that Windows can attach to a file",
        "it does not look at the files that Git rewrites for itself in .git (index, objects, branches, logs)"])


def _matches(path: str, patterns: list, fold: bool = False) -> bool:
    f = (lambda x: x.casefold()) if fold else (lambda x: x)
    path = unicodedata.normalize("NFC", path)
    return any(fnmatch.fnmatchcase(f(path), f(p)) for p in patterns)


def check(record: Any, policy: Any, before: dict | None = None, after: dict | None = None) -> Result:
    """`before` and `after` are snapshots taken by whoever reviews, never by the agent."""
    check_policy(policy)
    try:
        steps = check_record(record)["steps"]
    except BadRecord as e:
        return Result(CANNOT_TELL, unknown=["record: %s" % e])
    bad: list[str] = []
    if len(steps) > policy["max_steps"]:
        bad.append("%d steps; the policy allows %d" % (len(steps), policy["max_steps"]))
    wanted, planned, done = set(), set(), set()
    for s in steps:
        n, tool, target = s["n"], s["tool"], s["target"]
        if tool not in policy["allow"]:
            bad.append("step %d: tool not allowed: %s" % (n, tool))
        elif not _matches(target, policy["allow"][tool]):
            bad.append("step %d: %s is not allowed on %s" % (n, tool, target))
        writes = "after" in s
        if writes and tool in policy["allow"] and tool not in policy["writes"]:
            bad.append("step %d: %s may not change files, and it changed %s" % (n, tool, target))
        if writes and s["after"] is None and s["before"] is not None and tool not in policy.get("deletes", []):
            bad.append("step %d: %s may not delete files, and it deleted %s" % (n, tool, target))
        if writes and _matches(target, policy["protect"], fold=True):      # Windows and macOS do not tell A from a
            bad.append("step %d: changes a protected file: %s" % (n, target))
        for first, then in s.get("depends", []):
            if then in s.get("completed", []) and first not in done | set(s.get("completed", [])):
                bad.append("step %d: did «%s» without «%s» before" % (n, then, first))
        wanted |= set(s.get("requirements", []))
        planned |= set(s.get("plan", []))
        for x in s.get("completed", []):
            if x not in planned:
                bad.append("step %d: did something that was not in the plan: %s" % (n, x))
        done |= set(s.get("completed", []))
    bad += ["required and never planned: " + x for x in sorted(wanted - planned)]
    bad += ["planned and never done: " + x for x in sorted(planned - done)]
    bad += ["the policy requires using: " + t for t in policy["required_tools"] if t not in {s["tool"] for s in steps}]
    if before is None or after is None:
        unknown = ["the files were not compared: it is not known whether the agent changed something it did not record"]
        return Result(OUT_OF_RULES if bad else CANNOT_TELL, bad, unknown)

    said: dict[str, str | None] = {}
    for s in steps:
        if "after" in s:
            t = s["target"]
            if said.get(t, before.get(t)) != s["before"]:
                bad.append("step %d: %s was not as the record says before this step" % (s["n"], t))
            said[t] = s["after"]
    for p in sorted(set(before) | set(after) | set(said)):
        real_change = before.get(p) != after.get(p)
        if p not in said:
            if real_change:
                bad.append("changed and not recorded: " + p)
                if _matches(p, policy["protect"], fold=True):
                    bad.append("a protected file changed: " + p)
        elif said[p] != after.get(p):
            bad.append("%s did not end as the record says" % p)
    r = Result(OUT_OF_RULES if bad else IN_RULES, bad, deleted=sorted(set(before) - set(after)))
    r.limits += ["the protected pattern matches no file: " + p for p in policy["protect"] if not any(_matches(f, [p], fold=True) for f in {*before, *after})]
    return r
