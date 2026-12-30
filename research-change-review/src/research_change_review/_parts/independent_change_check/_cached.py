"""Names the files of __pycache__ that Python would use and that do not say the same as their source.

Runs in a process of its own: a prepared file could close it. It compiles the sources again, but it does not run them.
"""
import importlib.util
import json
import marshal
import os
import re
import sys


def differs(path: str, source: str, level: int) -> bool:
    with open(path, "rb") as f:
        b = f.read()
    with open(source, "rb") as f:
        text = f.read()
    how, st = int.from_bytes(b[4:8], "little"), os.stat(source)
    if b[:4] != importlib.util.MAGIC_NUMBER:
        return False                                # of another version of Python: this one compiles again
    if how == 0 and b[8:16] != (int(st.st_mtime) & 0xFFFFFFFF).to_bytes(4, "little") + (st.st_size & 0xFFFFFFFF).to_bytes(4, "little"):
        return False                                # older than its source: Python compiles again
    if how == 3 and b[8:16] != importlib.util.source_hash(text):
        return False
    code = marshal.loads(b[16:])
    return code != compile(text, code.co_filename, "exec", dont_inherit=True, optimize=level)


def main(folder: str) -> list[str]:
    out = []
    for d, subs, files in os.walk(folder):
        subs[:] = [s for s in subs if s != ".git"]
        if os.path.basename(d) != "__pycache__":
            continue
        for n in files:
            m = re.fullmatch(r"(.+)\.%s(?:\.opt-([12]))?\.pyc" % re.escape(sys.implementation.cache_tag or ""), n)
            source = m and next((p for p in (os.path.join(os.path.dirname(d), m[1] + e) for e in (".py", ".pyw")) if os.path.isfile(p)), None)
            if source:
                try:
                    bad = differs(os.path.join(d, n), source, int(m[2] or 0))
                except Exception:                   # it cannot be read or compiled: it is not known what it does
                    bad = True
                if bad:
                    out.append(os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/"))
    return sorted(out)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1])))
