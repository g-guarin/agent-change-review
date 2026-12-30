"""Demostración con doble clic. No usa internet y no instala nada.

Un agente simulado «simplifica» un cálculo estadístico. Sus propias pruebas pasan. Se revisa el cambio, usted decide, y al
final se comprueba que una alteración del registro se nota. Todo queda en RESULTADOS.

Double-click demonstration (in Spanish; add --en for English). No network, nothing installed.
"""
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "src"))
from research_change_review import close, decide, head, new_review  # noqa: E402
from research_change_review._parts import agent_step_record as steps  # noqa: E402
from research_change_review._parts import signed_lineage as lineage  # noqa: E402
from research_change_review.review import rules_for  # noqa: E402

EXAMPLE = os.path.join(HERE, "examples", "effect_size")
EN = "--en" in sys.argv
LANG = "en" if EN else "es"


def say(es, en):
    print(en if EN else es, flush=True)


def ask():
    """What the person types; nothing if there is nobody."""
    try:
        return input("> ").strip() if sys.stdin and sys.stdin.isatty() else ""
    except EOFError:
        return ""


SPANISH = {"simulated agent": "agente simulado", "simulated reviewer": "revisor simulado", "same size": "mismo tamaño", "3 and 5 people": "3 y 5 personas",
           "2 and 4 people": "2 y 4 personas", "no difference": "sin diferencia", "Same mean in both groups.": "Los dos grupos tienen la misma media.",
           "Pooled variance: (2*1 + 2*4) / 4 = 2.5.": "Varianza combinada: (2*1 + 2*4) / 4 = 2,5.",
           "Pooled variance: (2*1 + 4*16.3) / 6 = 11.2. Each group weighs by its size.": "Varianza combinada: (2*1 + 4*16,3) / 6 = 11,2. Cada grupo pesa según su tamaño.",
           "Pooled variance: (2 + 38.75) / 4 = 10.1875.": "Varianza combinada: (2 + 38,75) / 4 = 10,1875."}


def cases_here():
    """The cases of the example, with their explanations in the language of the demonstration."""
    with open(os.path.join(EXAMPLE, "cases.json"), encoding="utf-8") as f:
        c = json.load(f)
    if not EN:
        for d, ks in [(c, ("change_author", "case_author")), *[(x, ("id", "why")) for x in c["cases"]]]:
            for k in ks:
                d[k] = SPANISH[d[k]]
    return c


def write(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)


def agent_tests(folder):
    """Runs the tests the agent wrote for itself. They need no other tool."""
    code = "import sys; sys.path.insert(0, '.'); import test_effect as t; [getattr(t, n)() for n in dir(t) if n.startswith('test_')]"
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(folder, os.path.join(d, "x"))
        return subprocess.run([sys.executable, "-B", "-c", code], cwd=os.path.join(d, "x"), capture_output=True).returncode == 0


def record_of(after):
    """What the simulated agent wrote down."""
    a, b = steps.snapshot(os.path.join(EXAMPLE, "before")), steps.snapshot(after)
    return {"task": "Simplificar el cálculo de la d de Cohen sin cambiar sus resultados" if not EN else "Simplify Cohen's d without changing its results", "agent": "simulated agent" if EN else "agente simulado", "steps": [
        {"n": 1, "tool": "edit", "target": "effect.py", "purpose": "use the standard library", "requirements": ["simplify"], "plan": ["simplify", "test"],
         "completed": ["simplify"], "before": a["effect.py"], "after": b["effect.py"]},
        {"n": 2, "tool": "edit", "target": "test_effect.py", "purpose": "write tests", "before": None, "after": b["test_effect.py"]},
        {"n": 3, "tool": "run_tests", "target": "test_effect.py", "purpose": "see that they pass", "completed": ["test"], "depends": [["simplify", "test"]]}]}


def alter(folder, other):
    """Someone changes «refuted» to «not refuted» and rebuilds the whole chain so that it holds."""
    shutil.copytree(folder, other)
    p = os.path.join(other, "chain.jsonl")
    with open(p, encoding="utf-8") as f:
        old = lineage.Chain.from_jsonl(f.read())
    new = lineage.Chain()
    for e in old.entries:
        if e["kind"] in ("independent_check", "recommendation"):
            e["data"]["verdict"] = {"REFUTED": "NOT_REFUTED", "NOT_ACCEPTABLE": "ACCEPTABLE"}.get(e["data"]["verdict"], e["data"]["verdict"])
        new.append(e["kind"], e["data"], e["time"])
    assert new.problem() is None
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(new.to_jsonl())


def main():
    out = os.path.join(HERE, "RESULTADOS", datetime.now().strftime("%Y-%m-%d_%H%M%S"))
    os.makedirs(out)
    say("DEMOSTRACIÓN. El agente, el cambio y los autores son simulados; las comprobaciones y las firmas son reales.\n",
        "DEMONSTRATION. The agent, the change and the authors are simulated; the checks and the signatures are real.\n")
    print("\n".join(lineage.openssl_report(LANG)) + "\n", flush=True)
    with tempfile.TemporaryDirectory() as d:                      # the key only lives during the demonstration
        priv, pub, password = os.path.join(d, "k"), os.path.join(d, "k.pub"), secrets.token_urlsafe(16)
        lineage.new_key(priv, pub, password)
        with open(pub, encoding="ascii") as f:
            rules = rules_for({"persona": {"name": "Persona que revisa", "public_key": f.read()}})
        write(os.path.join(d, "rules.json"), rules)
        write(os.path.join(d, "cases.json"), cases_here())
        pin, before, done = lineage.fingerprint(rules), os.path.join(EXAMPLE, "before"), {}

        write(os.path.join(d, "context.json"), {
            "model": {"says": "Agente simulado" if not EN else "Simulated agent", "evidence": None},
            "instructions": {"says": "Simplificar sin cambiar resultados" if not EN else "Simplify without changing results", "evidence": "instructions.txt"},
            "assumptions": {"says": "Los dos grupos tienen el mismo tamaño" if not EN else "Both groups have the same size", "evidence": None}})
        os.makedirs(os.path.join(d, "evidence"))
        with open(os.path.join(d, "evidence", "instructions.txt"), "w", encoding="utf-8") as f:
            f.write("Simplify Cohen's d without changing its results.\n")

        def review(name, folder):
            after = os.path.join(EXAMPLE, folder)
            write(os.path.join(d, folder + ".json"), record_of(after))
            r = os.path.join(out, name)
            done[name] = new_review(r, before, after, os.path.join(d, folder + ".json"), os.path.join(EXAMPLE, "policy.json"),
                                    os.path.join(d, "cases.json"), os.path.join(d, "rules.json"), language=LANG,
                                    context=os.path.join(d, "context.json"), evidence=os.path.join(d, "evidence"), copies=True)
            return r, after

        ok = agent_tests(os.path.join(EXAMPLE, "after"))
        say("1. Las pruebas que el agente escribió para su propio cambio: %s" % ("PASAN" if ok else "FALLAN"),
            "1. The tests the agent wrote for its own change: %s" % ("PASS" if ok else "FAIL"))
        r, after = review("1_cambio_con_error", "after")
        noted = head(r)                                           # it stays with the person, outside the folder
        say("2. La revisión, con pruebas escritas por otro:\n", "2. The review, with tests written by someone else:\n")
        with open(os.path.join(r, "SHEET.md"), encoding="utf-8") as f:
            print(re.sub(r"\\(.)", r"\1", f.read()))
        say("¿Qué decide usted?  1. Rechazar   2. Aceptar   (sin respuesta: rechazar)", "What do you decide?  1. Reject   2. Accept   (no answer: reject)")
        yes = ask() == "2"
        why = ("Decisión de la demostración", "Decision of the demonstration")[EN]
        decide(r, "persona", "accept" if yes else "reject", why, priv, password, head=noted, before=before, after=after, evidence=os.path.join(d, "evidence"))
        v = close(r, pin, before, after, language=LANG, copies=True)
        words = {"ACCEPTED": "ACEPTADO", "REJECTED": "RECHAZADO", "INVALID": "ALTERADO", "INCOMPLETE": "SIN CERRAR"}
        shown = v.result if EN else words[v.result]
        say("3. Decisión firmada y verificada: %s" % shown, "3. Decision signed and verified: %s" % shown)

        alter(r, os.path.join(out, "2_registro_alterado"))
        w = close(os.path.join(out, "2_registro_alterado"), pin, before, after, language=LANG, copies=True)
        shown = w.result if EN else words[w.result]
        say("4. Otra persona cambia el resultado y rehace todo el registro. Al verificar: %s" % shown,
            "4. Someone changes the result and rebuilds the whole record. When verified: %s" % shown)

        review("3_cambio_correcto", "after_correct")
        good = done["3_cambio_correcto"] == "ACCEPTABLE"
        say("5. El mismo cambio, bien hecho: %s" % ("SE PUEDE ACEPTAR" if good else "NO PASA"), "5. The same change, done well: %s" % ("CAN BE ACCEPTED" if good else "DOES NOT PASS"))
    say("\nLas hojas están en .md, .txt y .pdf, en: " + out, "\nThe sheets are there as .md, .txt and .pdf, in: " + out)
    return ok and done["1_cambio_con_error"] == "NOT_ACCEPTABLE" and v.result == ("ACCEPTED" if yes else "REJECTED") and w.result == "INVALID" and good


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        code = 0 if main() else 1
        if code:
            say("\nATENCIÓN: algo no salió como se esperaba.", "\nWARNING: something did not come out as expected.")
    except lineage.NoOpenSSL:
        code = 3
        say("\nFalta OpenSSL 3, que hace las firmas. Viene con Git para Windows.", "\nOpenSSL 3 is missing; it makes the signatures. It comes with Git for Windows.")
    say("\nIntro para cerrar.", "\nEnter to close.")
    ask()
    raise SystemExit(code)
