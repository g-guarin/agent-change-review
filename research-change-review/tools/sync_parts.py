"""Copies the three parts from their own repositories, next to this one, and writes down their fingerprints."""
import hashlib
import json
import os
import shutil

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(HERE, "src", "research_change_review", "_parts")
PARTS = {"agent-step-record": "agent_step_record", "signed-lineage": "signed_lineage", "independent-change-check": "independent_change_check"}
prints = {}
for repo, name in PARTS.items():
    source = os.path.join(os.path.dirname(HERE), repo, "src", name)
    os.makedirs(os.path.join(DEST, name), exist_ok=True)
    for n in sorted(os.listdir(source)):
        if n.endswith(".py"):
            shutil.copyfile(os.path.join(source, n), os.path.join(DEST, name, n))
            with open(os.path.join(source, n), "rb") as f:
                prints[name + "/" + n] = hashlib.sha256(f.read()).hexdigest()
with open(os.path.join(DEST, "PARTS.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(prints, f, indent=1)
print(len(prints), "files")
