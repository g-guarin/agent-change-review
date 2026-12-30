"""A local chain of entries: each entry carries the fingerprint of the one before it.

It shows that something was altered; it does not prevent it. Someone who rebuilds the whole chain is only noticed with
something kept outside it: an anchor, or a person's signature over the last entry (see verify.py).
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

FIRST = "0" * 64
FIELDS = ("i", "kind", "data", "time", "prev")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_MAX_INT = 2 ** 53 - 1


def _check(v: Any) -> None:
    if v is None or isinstance(v, bool):
        return
    if isinstance(v, int):
        if abs(v) > _MAX_INT:
            raise ValueError("integer too large: write it as text")
    elif isinstance(v, str):
        if any(0xD800 <= ord(c) <= 0xDFFF for c in v):
            raise ValueError("text is not valid Unicode")
    elif isinstance(v, (list, tuple)):
        for x in v:
            _check(x)
    elif isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str):
                raise TypeError("keys must be text")
            _check(k)
            _check(x)
    else:                                     # floats too: their text form changes between languages
        raise TypeError("type not allowed: %s (write decimals as text)" % type(v).__name__)


def canonical(v: Any) -> bytes:
    """One single byte form per value. Text, whole numbers, true/false, null, lists and objects only."""
    _check(v)
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def fingerprint(v: Any) -> str:
    return hashlib.sha256(canonical(v)).hexdigest()


def is_sha256(x: Any) -> bool:
    return isinstance(x, str) and _SHA.match(x) is not None


def load_json(text: str) -> Any:
    """json.loads, but repeated keys and NaN/Infinity are errors."""
    def pairs(ps):
        d = {}
        for k, x in ps:
            if k in d:
                raise ValueError("repeated key: %r" % k)
            d[k] = x
        return d

    def constant(name):
        raise ValueError("value not allowed: " + name)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


class Chain:
    def __init__(self) -> None:
        self._entries: list[bytes] = []       # kept as bytes so that nobody can edit an entry in place

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def entries(self) -> list[dict]:
        return [json.loads(x) for x in self._entries]

    @property
    def head(self) -> str:
        return json.loads(self._entries[-1])["hash"] if self._entries else FIRST

    def anchor(self) -> dict:
        """Keep this outside the folder of the chain: another device, a message, a time-stamping service."""
        return {"length": len(self), "head": self.head}

    def append(self, kind: str, data: dict, time: str | None = None) -> dict:
        if not isinstance(kind, str) or not kind or not isinstance(data, dict):
            raise ValueError("an entry needs a kind (text) and data (object)")
        e = {"i": len(self), "kind": kind, "data": data, "prev": self.head,
             "time": time or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        e["hash"] = fingerprint(e)
        self._entries.append(canonical(e))
        return json.loads(self._entries[-1])

    def to_jsonl(self) -> str:
        return "".join(x.decode("ascii") + "\n" for x in self._entries)

    @staticmethod
    def from_jsonl(text: str) -> "Chain":
        """Reads the shape only. Whether the links hold is answered by `problem`."""
        c = Chain()
        for n, line in enumerate(text.split("\n"), 1):
            if not line.strip():
                continue
            try:
                e = load_json(line)
                if not isinstance(e, dict) or set(e) != set(FIELDS) | {"hash"}:
                    raise ValueError("fields missing or not recognised")
                if type(e["i"]) is not int or not isinstance(e["kind"], str) or not isinstance(e["time"], str) or not isinstance(e["data"], dict):
                    raise ValueError("a field has the wrong type")
                if not is_sha256(e["prev"]) or not is_sha256(e["hash"]):
                    raise ValueError("a fingerprint is malformed")
                c._entries.append(canonical(e))
            except (ValueError, TypeError, RecursionError) as x:
                raise ValueError("line %d: %s" % (n, x)) from None
        return c

    def problem(self, anchor: dict | None = None) -> str | None:
        """None if the chain holds; otherwise, the first thing that does not."""
        prev, heads = FIRST, [FIRST]
        for pos, e in enumerate(self.entries):
            if e["i"] != pos:
                return "entry %d: out of sequence (an entry was removed, added or moved)" % pos
            if e["prev"] != prev:
                return "entry %d: does not follow the previous one" % pos
            if fingerprint({k: e[k] for k in FIELDS}) != e["hash"]:
                return "entry %d: its content was changed" % pos
            prev = e["hash"]
            heads.append(prev)
        if anchor is not None:
            if not isinstance(anchor, dict) or type(anchor.get("length")) is not int or anchor["length"] < 0 or not is_sha256(anchor.get("head")):
                return "the anchor is malformed"
            if anchor["length"] > len(self):
                return "the chain is shorter than its anchor: entries were removed at the end"
            if heads[anchor["length"]] != anchor["head"]:
                return "the chain was rewritten after it was anchored"
        return None
