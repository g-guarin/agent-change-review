"""Command line. Passwords are typed by the person; they are never arguments."""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys

from . import Chain, decide, fingerprint, load_json, new_key, openssl_warning, start, verify


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def _new(path: str, text: str) -> None:
    with open(path, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _add(path: str, line: str) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(line)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="signed-lineage")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("new-key", help="create a key protected by a password"); s.add_argument("private"); s.add_argument("public")
    s = sp.add_parser("rules-fingerprint"); s.add_argument("rules")
    s = sp.add_parser("start"); s.add_argument("rules"); s.add_argument("chain")
    s = sp.add_parser("add"); s.add_argument("chain"); s.add_argument("kind"); s.add_argument("data", help="JSON file")
    s = sp.add_parser("decide"); s.add_argument("rules"); s.add_argument("chain"); s.add_argument("decisions")
    s.add_argument("--person", required=True); s.add_argument("--decision", required=True, choices=("accept", "reject"))
    s.add_argument("--reason", required=True); s.add_argument("--key", required=True)
    s = sp.add_parser("anchor", help="print what must be kept elsewhere"); s.add_argument("chain")
    s = sp.add_parser("verify"); s.add_argument("rules"); s.add_argument("chain"); s.add_argument("decisions", nargs="?")
    s.add_argument("--rules-fingerprint"); s.add_argument("--anchor", help="JSON file")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "new-key":
            p = getpass.getpass("New password: ")
            if p != getpass.getpass("Again: "):
                raise ValueError("the passwords differ")
            print(new_key(a.private, a.public, p))
            return 0
        if a.cmd == "rules-fingerprint":
            print(fingerprint(load_json(_read(a.rules))))
            return 0
        if a.cmd == "start":
            _new(a.chain, start(load_json(_read(a.rules))).to_jsonl())
            return 0
        chain = Chain.from_jsonl(_read(a.chain))
        if a.cmd == "add":
            if chain.problem() or not len(chain):
                raise ValueError("the chain does not hold; nothing was added")
            chain.append(a.kind, load_json(_read(a.data)))
            _add(a.chain, chain.to_jsonl().rstrip("\n").split("\n")[-1] + "\n")
            return 0
        if a.cmd == "anchor":
            print(json.dumps(chain.anchor()))
            return 0
        rules = load_json(_read(a.rules))
        if a.cmd == "decide":
            w = openssl_warning()
            if w:
                print(w, file=sys.stderr)
            d = decide(chain, rules, a.person, a.decision, a.reason, a.key, getpass.getpass("Password of the key: "))
            _add(a.decisions, json.dumps(d, sort_keys=True) + "\n")
            return 0
        ds = [load_json(x) for x in _read(a.decisions).split("\n") if x.strip()] if a.decisions and os.path.exists(a.decisions) else []
        r = verify(chain, rules, ds, a.rules_fingerprint, load_json(_read(a.anchor)) if a.anchor else None)
        print("\n".join([r.result, *("- " + x for x in r.reasons), *("limit: " + x for x in r.limits)]))
        return {"ACCEPTED": 0, "REJECTED": 1, "INVALID": 2}.get(r.result, 3)
    except (OSError, ValueError, TypeError, RuntimeError) as e:
        print("Not done: %s" % e, file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
