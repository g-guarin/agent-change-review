"""How the change came about: which model, with which instructions, under which assumptions, and what was discarded.

Six fixed questions. Each answer may name a file that backs it. What nobody answered is shown as missing. There is no score:
a file that is there shows that it was kept, not that what it says is true.
"""
from __future__ import annotations

import hashlib
import os
from typing import Any

from ._parts.agent_step_record.record import _path

FIELDS = ("model", "model_version", "instructions", "assumptions", "constraints", "discarded")
WITH_FILE, WITHOUT_FILE, FILE_NOT_FOUND, FILE_EMPTY, MISSING = "WITH_FILE", "WITHOUT_FILE", "FILE_NOT_FOUND", "FILE_EMPTY", "MISSING"


def check_context(c: Any) -> dict:
    """{field: null | {"says": text, "evidence": null | relative path}}. A field that is not there counts as missing."""
    if not isinstance(c, dict) or set(c) - set(FIELDS):
        raise ValueError("the fields can only be: " + ", ".join(FIELDS))
    for k, v in c.items():
        if v is None:
            continue
        if not isinstance(v, dict) or set(v) != {"says", "evidence"} or not isinstance(v["says"], str) or not any(x.isprintable() and not x.isspace() for x in v["says"]):
            raise ValueError("%s must be null, or have exactly: says (text) and evidence (a path or null)" % k)
        if v["evidence"] is not None:
            _path(v["evidence"])
    return c


def look(c: dict, evidence: str | None) -> list[dict]:
    """One entry for each field, always the six. Of the files, only the name and the SHA-256 are kept: they may hold private text."""
    check_context(c)
    if evidence is None and any(v and v["evidence"] for v in c.values()):
        raise ValueError("the context names files: give the folder where they are")
    out = []
    for k in FIELDS:
        v, sha = c.get(k), None
        if v is None:
            out.append({"field": k, "state": MISSING, "says": None, "evidence": None, "sha256": None})
            continue
        state = WITHOUT_FILE
        if v["evidence"]:
            root = os.path.realpath(evidence)
            p = os.path.realpath(os.path.join(root, *v["evidence"].split("/")))
            state = FILE_NOT_FOUND
            if os.path.isfile(p) and p.startswith(root + os.sep):          # a link could lead outside
                with open(p, "rb") as f:
                    raw = f.read()
                sha, state = hashlib.sha256(raw).hexdigest(), WITH_FILE if raw.strip() else FILE_EMPTY
        out.append({"field": k, "state": state, "says": v["says"], "evidence": v["evidence"], "sha256": sha})
    return out
