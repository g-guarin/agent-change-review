from __future__ import annotations

import argparse
import getpass
import json
import os
import sys

from . import close, decide, new_review
from ._parts import agent_step_record as steps
from ._parts import signed_lineage as lineage
from .review import head, rules_for


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="research-change-review")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("new-key", help="create a person's key, protected by a password"); s.add_argument("private"); s.add_argument("public")
    s = sp.add_parser("rules", help="write the rules and print their fingerprint"); s.add_argument("output"); s.add_argument("--decisions-needed", type=int, default=1)
    s.add_argument("--person", nargs=3, action="append", required=True, metavar=("ID", "NAME", "PUBLIC_KEY_FILE"))
    s = sp.add_parser("snapshot"); s.add_argument("folder"); s.add_argument("output")
    s = sp.add_parser("review"); s.add_argument("folder")
    for x in ("before", "after", "record", "policy", "cases", "rules"):
        s.add_argument("--" + x, required=True)
    s.add_argument("--context", help="JSON file: model, instructions, assumptions, what was discarded"); s.add_argument("--evidence", help="folder of the files that the context names")
    s.add_argument("--seconds", type=float, default=20)
    s = sp.add_parser("decide"); s.add_argument("folder"); s.add_argument("--person", required=True); s.add_argument("--key", required=True)
    s.add_argument("--head", required=True, help="the fingerprint that `review` printed"); s.add_argument("--before", required=True); s.add_argument("--after", required=True)
    s.add_argument("--decision", choices=("accept", "reject"), required=True); s.add_argument("--reason", required=True)
    s.add_argument("--evidence", help="the same folder given to `review`, if there was one")
    s = sp.add_parser("close", help="verify everything again"); s.add_argument("folder"); s.add_argument("--rules-fingerprint")
    s.add_argument("--before"); s.add_argument("--after")
    for x in ("review", "close"):
        sp.choices[x].add_argument("--language", choices=("en", "es"), default="en")
        sp.choices[x].add_argument("--copies", action="store_true", help="also write the page as plain text and as PDF")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "new-key":
            p = getpass.getpass("New password: ")
            if p != getpass.getpass("Again: "):
                raise ValueError("the passwords differ")
            print(lineage.new_key(a.private, a.public, p))
        elif a.cmd == "rules":
            people = {}
            for pid, name, key in a.person:
                with open(key, encoding="ascii") as f:
                    people[pid] = {"name": name, "public_key": f.read()}
            r = rules_for(people, a.decisions_needed)
            with open(a.output, "x", encoding="utf-8", newline="\n") as f:
                json.dump(r, f, indent=1, ensure_ascii=False)
            print(lineage.fingerprint(r))
        elif a.cmd == "snapshot":
            with open(a.output, "x", encoding="utf-8", newline="\n") as f:
                json.dump(steps.snapshot(a.folder), f, indent=1, ensure_ascii=False)
        elif a.cmd == "review":
            r = new_review(a.folder, a.before, a.after, a.record, a.policy, a.cases, a.rules, a.seconds, a.language, a.context, a.evidence, a.copies)
            print("%s\n%s\nfingerprint of the review (write it down): %s" % (r, os.path.join(a.folder, "SHEET.md"), head(a.folder)))
            return {"ACCEPTABLE": 0, "NOT_ACCEPTABLE": 1}.get(r, 3)
        elif a.cmd == "decide":
            w = lineage.openssl_warning()
            if w:
                print(w, file=sys.stderr)
            decide(a.folder, a.person, a.decision, a.reason, a.key, getpass.getpass("Password of the key: "), head=a.head, before=a.before, after=a.after, evidence=a.evidence)
        else:
            r = close(a.folder, a.rules_fingerprint, a.before, a.after, language=a.language, copies=a.copies)
            print("\n".join([r.result, *("- " + x for x in r.reasons), *("limit: " + x for x in r.limits)]))
            return {"ACCEPTED": 0, "REJECTED": 1, "INVALID": 2}.get(r.result, 3)
        return 0
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as e:
        print("Not done: %s" % e, file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
