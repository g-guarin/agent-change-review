from __future__ import annotations

import argparse
import json
import sys

from . import check, load_json


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="independent-change-check")
    ap.add_argument("before", help="folder before the change"); ap.add_argument("after", help="folder after the change")
    ap.add_argument("cases", help="JSON file"); ap.add_argument("--seconds", type=float, default=20)
    a = ap.parse_args(argv)
    try:
        with open(a.cases, encoding="utf-8") as f:
            r = check(a.before, a.after, load_json(f.read()), a.seconds)
    except (OSError, ValueError) as e:
        print("Not done: %s" % e, file=sys.stderr)
        return 4
    print("%s (%d of %d cases pass)" % (r.verdict, r.passed, r.total))
    if r.compared:
        print("compared with the code before the change on %d inputs" % r.compared)
    if r.excluded:
        print("%d cases had been removed before the check" % r.excluded)
    for x in r.counterexamples:
        print("- " + json.dumps(x, ensure_ascii=False))
    print("\n".join([*("? " + x for x in r.unknown), *("limit: " + x for x in r.limits)]))
    return {"NOT_REFUTED": 0, "REFUTED": 1}.get(r.verdict, 3)


if __name__ == "__main__":
    raise SystemExit(main())
