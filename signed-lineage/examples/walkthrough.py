"""From the key to the verification, with a throwaway key. Nothing is left on disk."""
import os
import secrets
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import signed_lineage as L

print("\n".join(L.openssl_report()))

with tempfile.TemporaryDirectory() as d:
    key, pub, password = os.path.join(d, "ana.key"), os.path.join(d, "ana.pub"), secrets.token_urlsafe(12)
    L.new_key(key, pub, password)
    with open(pub, encoding="ascii") as f:
        rules = {"name": "example", "required": ["change", "check"], "optional": [], "decisions_needed": 1, "people": {"ana": {"name": "Ana", "public_key": f.read()}}}
    pin = L.fingerprint(rules)
    chain = L.start(rules)
    chain.append("change", {"file": "effect.py"})
    print("without the check:  ", L.verify(chain, rules, [], pin).result)
    chain.append("check", {"cases": "4 of 4"})
    print("without a decision: ", L.verify(chain, rules, [], pin).result)
    yes = L.decide(chain, rules, "ana", "accept", "I read the change and the cases", key, password)
    print("signed:             ", L.verify(chain, rules, [yes], pin).result)
    chain.append("change", {"file": "another.py"})
    print("changed afterwards: ", L.verify(chain, rules, [yes], pin).result)
