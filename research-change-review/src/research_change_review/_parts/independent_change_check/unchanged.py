"""Inputs for comparing the code before and after a change that must not alter results.

They come from what the function receives, as described by the author of the cases, and never from the change:
  {"why": text, "arguments": {name: {"kind": ..., "min_length": n, "missing": bool}}, "same_length": bool}

kinds: "numbers", "probabilities" and "categories" are lists; "table" is a list of rows of the same size.
missing: some values are None. same_length: the lists go in pairs, so all have the same length.
"""
from __future__ import annotations

import random
from typing import Any

KINDS = ("numbers", "probabilities", "categories", "table")
INPUTS, ENOUGH = 200, 50                    # how many are made, and how many the old code must answer


def problem(u: Any) -> str | None:
    """What is wrong with the description, or None."""
    if not isinstance(u, dict) or set(u) - {"same_length"} != {"why", "arguments"} or not isinstance(u["why"], str) or type(u.get("same_length", False)) is not bool:
        return "unchanged needs exactly: why, arguments; and same_length, if the lists go in pairs"
    if not isinstance(u["arguments"], dict) or not u["arguments"]:
        return "unchanged has no arguments"
    for name, a in u["arguments"].items():
        if not name.isidentifier() or not isinstance(a, dict) or set(a) - {"min_length", "missing"} != {"kind"} or a["kind"] not in KINDS:
            return "each argument of unchanged needs a kind (%s); and min_length or missing, if they apply" % ", ".join(KINDS)
        if type(a.get("missing", False)) is not bool or type(a.get("min_length", 2)) is not int or not 1 <= a.get("min_length", 2) <= 50:
            return "in unchanged, missing must be true or false and min_length a whole number from 1 to 50"
    return None


def _value(r: random.Random, kind: str, style: int):
    if kind == "categories":
        return r.randint(1, 3)
    if kind == "probabilities":
        return round(r.random() * (0.05 if r.random() < 0.5 else 1), 4)
    return (r.randint(1, 4), r.randint(-10, 20), round(r.uniform(-5, 15), 2))[style]      # repeated values, whole numbers, decimals


def inputs(u: dict, seed: str) -> list[dict]:
    """Always the same ones for the same seed."""
    r, out = random.Random(seed), []
    lowest = {n: a.get("min_length", 2) for n, a in u["arguments"].items()}
    for i in range(INPUTS):
        one, style, common = {}, i % 3, r.randint(max(lowest.values()), max(lowest.values()) + 7)
        for n, a in u["arguments"].items():
            size = common if u.get("same_length") else r.randint(lowest[n], lowest[n] + 7)
            if a["kind"] == "table":
                width = r.randint(2, 5)
                one[n] = [[_value(r, "numbers", style) for _ in range(width)] for _ in range(size)]
            else:
                one[n] = [_value(r, a["kind"], style) for _ in range(size)]
                if a.get("missing") and i % 2:
                    one[n][r.randrange(size)] = None
        out.append(one)
    return out
