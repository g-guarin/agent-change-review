"""Runs the cases inside a separate Python. Its only input is a JSON file; each answer is written as soon as it exists."""
import contextlib
import importlib
import json
import os
import sys


def plain(x):
    """Numbers and arrays of other libraries, and tables (as {column: [values]}), also inside a list or an object."""
    if hasattr(x, "tolist"):
        return x.tolist()
    if hasattr(x, "columns") and hasattr(x, "to_dict"):
        if len({str(c) for c in x.columns}) != len(list(x.columns)):
            raise TypeError("the table has two columns with the same name; an adapter must turn it into simple data")
        return x.to_dict("list")
    raise TypeError("the answer is a %s; an adapter must turn it into simple data" % type(x).__name__)


def inside(module, folder):
    where, root = getattr(module, "__file__", None), os.path.realpath(folder)
    try:
        return bool(where) and os.path.commonpath([os.path.realpath(where), root]) == root
    except ValueError:                             # another drive
        return False


def watch(folder, seen):
    """Notes in `seen` whether a function of the project runs, and then stops looking."""
    known = {}

    def look(frame, event, arg):
        name = frame.f_code.co_filename
        if event == "call" and frame.f_code.co_name != "<module>":
            if name not in known:
                known[name] = os.path.isabs(name) and os.path.realpath(name).startswith(os.path.realpath(folder) + os.sep)
            if known[name]:
                seen.append(True)
                sys.setprofile(None)
    return look


def main():
    folder, job, answers = sys.argv[1:4]
    with open(job, encoding="utf-8") as f:
        j = json.load(f)
    sys.path[0:1] = j["path"]                # it was the folder of this file: its names must not hide those under test
    os.chdir(folder)
    with open(answers, "a", encoding="utf-8") as out, open(os.devnull, "w") as quiet, contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
        for c in j["cases"]:
            try:
                f = importlib.import_module(j["module"])
                tested = importlib.import_module(j["tested"]) if j["tested"] else f        # with an adapter, the module it leads to
                if not inside(tested, folder):     # the same name can belong to an installed module, or to one already loaded
                    out.write(json.dumps({"id": c["id"], "elsewhere": True, "error": "%s is not in the folder" % (j["tested"] or j["module"])}) + "\n")
                    out.flush()
                    continue
                for part in j["function"].split("."):
                    f = getattr(f, part)
                seen = []
                if j["tested"]:
                    sys.setprofile(watch(folder, seen))
                try:
                    value = f(**c["input"])
                finally:
                    sys.setprofile(None)
                line = json.dumps({"id": c["id"], "value": value, **({"unused": True} if j["tested"] and not seen else {})}, allow_nan=False, default=plain)
            except BaseException as e:             # also SystemExit: the program under test must not end this one quietly
                line = json.dumps({"id": c["id"], "error": "%s: %s" % (type(e).__name__, str(e)[:200])})
            out.write(line + "\n")
            out.flush()


main()
