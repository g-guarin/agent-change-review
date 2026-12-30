from __future__ import annotations

import argparse
import json
import sys

from . import check, load_json, snapshot


def _read(p):
    with open(p, encoding="utf-8") as f:
        return load_json(f.read())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="agent-step-record")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("snapshot", help="fingerprint of every file in a folder"); s.add_argument("folder"); s.add_argument("output")
    s = sp.add_parser("check"); s.add_argument("record"); s.add_argument("policy"); s.add_argument("--before"); s.add_argument("--after")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "snapshot":
            photo = snapshot(a.folder)
            with open(a.output, "x", encoding="utf-8", newline="\n") as f:
                json.dump(photo, f, indent=1, ensure_ascii=False)
            return 0
        policy = _read(a.policy)
        try:
            record = _read(a.record)
        except ValueError as e:
            record = str(e)
        r = check(record, policy, _read(a.before) if a.before else None, _read(a.after) if a.after else None)
    except (OSError, ValueError) as e:
        print("Not done: %s" % e, file=sys.stderr)
        return 4
    print("\n".join([r.verdict, *("- " + x for x in r.problems), *("deleted: " + x for x in r.deleted), *("? " + x for x in r.unknown), *("limit: " + x for x in r.limits)]))
    return {"IN_RULES": 0, "OUT_OF_RULES": 1}.get(r.verdict, 3)


if __name__ == "__main__":
    raise SystemExit(main())
