"""The page for the person who decides, in English or Spanish."""
from __future__ import annotations

import json
import re
import unicodedata

W = {
    "en": {
        "legend": "Each part says where it comes from: *measured* by the tool, *derived* from what was measured, or *declared* by someone.",
        "measured": "measured", "derived": "derived", "declared": "declared",
        "title": "Review of a change proposed by an AI agent", "task": "Task", "agent": "Agent",
        "ACCEPTABLE": "The change can be accepted", "NOT_ACCEPTABLE": "The change should not be accepted", "CANNOT_TELL": "There is not enough to decide",
        "q1": "Did the agent keep to its rules, and did it record everything it changed?", "q2": "Does it pass tests written by someone else, without breaking what worked?",
        "IN_RULES": "Yes", "OUT_OF_RULES": "No", "NOT_REFUTED": "Yes, in all the cases tried", "REFUTED": "No", "cases": "cases pass", "steps": "steps recorded",
        "found": "What was found", "input": "with", "expected": "it should give", "got": "it gives", "healthy": "it worked before", "wanted": "this is what had to be fixed",
        "error": "an error", "compared": "Compared with the code before the change, which was not to give other results: %d inputs", "excluded": "Cases removed before the check: %d", "unknown": "What could not be established", "decision": "Decision", "none": "Nobody has decided yet.",
        "ACCEPTED": "Accepted", "REJECTED": "Rejected", "INCOMPLETE": "Not closed", "INVALID": "Altered", "signed": "signed by", "limits": "What this does not prove",
        "l": ["Passing these cases does not mean the program is correct.", "The signature shows which key decided; not that what was recorded is true.",
              "Who wrote the cases, and whether they saw the change, is declared by whoever prepares the review.",
              "The record lets an alteration be noticed; it does not prevent it.",
              "A program made to deceive could read the expected answers and pass."],
        "deleted": "Files deleted", "adapter": "To test it, the author of the cases wrote a small program in between (adapter)",
        "howlimit": "This was written by whoever prepared the review. A file shows that it was kept, not that it is true.",
        "how": "How the change came about", "nocontext": "Nobody recorded which model made the change, with which instructions, or what it assumed.",
        "model": "Model", "model_version": "Version of the model", "instructions": "Instructions it received", "assumptions": "What it assumed",
        "constraints": "Limits it was given", "discarded": "What it discarded, and why",
        "WITH_FILE": "file kept", "WITHOUT_FILE": "stated, without a file", "FILE_NOT_FOUND": "the file named is not there", "FILE_EMPTY": "the file named is empty", "MISSING": "missing"},
    "es": {
        "legend": "Cada parte dice de dónde sale: *medido* por la herramienta, *derivado* de lo medido, o *declarado* por alguien.",
        "measured": "medido", "derived": "derivado", "declared": "declarado",
        "title": "Revisión de un cambio propuesto por un agente de IA", "task": "Tarea", "agent": "Agente",
        "ACCEPTABLE": "El cambio se puede aceptar", "NOT_ACCEPTABLE": "El cambio no debería aceptarse", "CANNOT_TELL": "No alcanza para decidir",
        "q1": "¿El agente respetó sus reglas y anotó todo lo que cambió?", "q2": "¿Pasa pruebas escritas por otro, sin dañar lo que funcionaba?",
        "IN_RULES": "Sí", "OUT_OF_RULES": "No", "NOT_REFUTED": "Sí, en todos los casos probados", "REFUTED": "No", "cases": "casos pasan", "steps": "pasos anotados",
        "found": "Lo que se encontró", "input": "con", "expected": "debe dar", "got": "da", "healthy": "antes funcionaba", "wanted": "es lo que había que arreglar",
        "error": "un error", "compared": "Comparado con el código anterior, que no debía cambiar de resultados: %d entradas", "excluded": "Casos retirados antes de la revisión: %d", "unknown": "Lo que no se pudo establecer", "decision": "Decisión", "none": "Todavía no ha decidido nadie.",
        "ACCEPTED": "Aceptado", "REJECTED": "Rechazado", "INCOMPLETE": "Sin cerrar", "INVALID": "Alterado", "signed": "firmado por", "limits": "Qué no demuestra",
        "l": ["Pasar estos casos no quiere decir que el programa sea correcto.", "La firma muestra qué clave decidió; no que lo anotado sea cierto.",
              "Quién escribió los casos, y si había visto el cambio, lo declara quien prepara la revisión.",
              "El registro permite notar una alteración; no la impide.",
              "Un programa hecho para engañar podría leer las respuestas esperadas y pasar."],
        "deleted": "Archivos borrados", "adapter": "Para probarlo, quien escribió los casos hizo un pequeño programa intermedio (adaptador)",
        "howlimit": "Esto lo escribió quien preparó la revisión. Un archivo muestra que se guardó, no que sea cierto.",
        "how": "Cómo se llegó al cambio", "nocontext": "Nadie anotó qué modelo hizo el cambio, con qué instrucciones ni qué supuso.",
        "model": "Modelo", "model_version": "Versión del modelo", "instructions": "Instrucciones que recibió", "assumptions": "Qué supuso",
        "constraints": "Límites que se le pusieron", "discarded": "Qué descartó y por qué",
        "WITH_FILE": "con archivo guardado", "WITHOUT_FILE": "declarado, sin archivo", "FILE_NOT_FOUND": "el archivo que nombra no está", "FILE_EMPTY": "el archivo que nombra está vacío", "MISSING": "falta"}}


# Messages of the three parts, for the Spanish sheet. What is not here is shown in English.
ES = [(re.compile(a + r"\Z", re.S), b) for a, b in [
    (r"step (\d+): tool not allowed: (.*)", r"paso \1: herramienta no permitida: \2"),
    (r"step (\d+): (.*) is not allowed on (.*)", r"paso \1: «\2» no está permitido sobre \3"),
    (r"step (\d+): (.*) may not delete files, and it deleted (.*)", r"paso \1: «\2» no puede borrar archivos, y borró \3"),
    (r"(.*): the adapter did not run any function of the project", r"\1: el adaptador no usó ninguna función del proyecto"),
    (r"the change moves (.*) in or out of src/: .*", r"el cambio saca o mete «\1» en src/: no se sabe si lo que se instala es lo que se probó"),
    (r"the change brings (.*), which takes the place of a library with that name", r"el cambio trae «\1», que ocupa el lugar de una biblioteca con ese nombre"),
    (r"there is compiled code that does not say the same as its source, and Python would use it: (.*)", r"hay código compilado que no dice lo mismo que su fuente, y Python lo usaría: \1"),
    (r"the change brings compiled code that Python uses without looking at its source, and it was not tested: (.*)", r"el cambio trae código compilado que Python usa sin mirar su fuente, y no se probó: \1"),
    (r"(.*) is both in the folder and in src/: .*", r"«\1» está en la carpeta y también en src/: no se sabe cuál se usa"),
    (r"(.*): there is more than one answer; .*", r"\1: hay más de una respuesta; el código que se prueba pudo escribir la suya"),
    (r"step (\d+): changes a protected file: (.*)", r"paso \1: cambia un archivo protegido: \2"),
    (r"step (\d+): did «(.*)» without «(.*)» before", r"paso \1: hizo «\2» sin haber hecho antes «\3»"),
    (r"step (\d+): did something that was not in the plan: (.*)", r"paso \1: hizo algo que no estaba en el plan: \2"),
    (r"step (\d+): (.*) was not as the record says before this step", r"paso \1: \2 no estaba como dice el registro antes de ese paso"),
    (r"required and never planned: (.*)", r"se pidió y nunca se planeó: \1"),
    (r"planned and never done: (.*)", r"se planeó y nunca se hizo: \1"),
    (r"the policy requires using: (.*)", r"las reglas exigen usar: \1"),
    (r"(\d+) steps; the policy allows (\d+)", r"\1 pasos; las reglas permiten \2"),
    (r"changed and not recorded: (.*)", r"cambió y no se anotó: \1"),
    (r"a protected file changed: (.*)", r"cambió un archivo protegido: \1"),
    (r"(.*) did not end as the record says", r"\1 no quedó como dice el registro"),
    (r"record: (.*)", r"el registro no se puede usar: \1"),
    (r"the files were not compared: .*", r"no se compararon los archivos"),
    (r"more cases were removed \((\d+)\) than kept \((\d+)\)", r"se retiraron más casos (\1) de los que quedaron (\2)"),
    (r"the changed code did not answer, or gave more than one answer, on (\d+) of the inputs made to compare it", r"el código cambiado no respondió, o dio más de una respuesta, en \1 de las entradas hechas para compararlo"),
    (r"the code before the change answered only (\d+) of the (\d+) inputs made to compare it", r"el código anterior solo respondió \1 de las \2 entradas hechas para compararlo"),
    (r"the cases were written by the author of the change", r"los casos los escribió el mismo autor del cambio"),
    (r"whoever wrote the cases had seen the change", r"quien escribió los casos ya había visto el cambio"),
    (r"there are no healthy cases: .*", r"no hay casos sanos: nadie miró si algo se dañó"),
    (r"(.*): the code before the change did not answer in time", r"\1: el código anterior no respondió a tiempo"),
    (r"(.*): it was not healthy; it already failed before the change(.*)", r"\1: no era un caso sano; ya fallaba antes del cambio\2"),
    (r"(.*): it already passed before; it does not show what the change fixes", r"\1: ya pasaba antes; no muestra qué arregla el cambio"),
    (r"(.*): the changed code did not answer .*", r"\1: el código cambiado no respondió (muy lento, o cerró el programa)"),
    (r"(.*): it passes one time and not the other", r"\1: pasa una vez y otra no"),
    (r"step (\d+): (.*) may not change files, and it changed (.*)", r"paso \1: «\2» no puede cambiar archivos, y cambió \3"),
    (r"the code to test \((.*)\) was not found in the folder", r"el código que se debía probar (\1) no estaba en la carpeta"),
    (r"inputs/(.*) is not the one reviewed", r"inputs/\1 no es el que se revisó"),
    (r"the code «(.*)» is not the one reviewed", r"el código «\1» no es el que se revisó"),
    (r"SHEET\.md does not say what the chain says", r"la hoja no dice lo mismo que el registro"),
    (r"SHEET\.(txt|pdf) does not say what the chain says", r"la copia de la hoja en \1 no dice lo mismo que el registro"),
    (r"the chain does not have .*", r"el registro no tiene la forma de una revisión"),
    (r"decision of (.*): .*", r"la decisión de \1 no corresponde a este registro"),
    (r"decision \d+: the signature of (.*) does not hold", r"la firma de \1 no es válida"),
    (r"the rules are not the ones expected", r"las reglas no son las acordadas"),
    (r"the chain was not started under these rules", r"el registro no empezó con estas reglas"),
    (r"entry (\d+).*", r"el registro \1 está alterado"),
    (r"the record and the cases do not name the same author of the change", r"el registro y los casos no nombran al mismo autor del cambio"),
    (r"signed decisions: (\d+) of (\d+)", r"decisiones firmadas: \1 de \2"),
    (r"the fingerprint of the rules was not given: .*", r"no se dio la huella de las reglas: no se sabe si son las acordadas"),
    (r"(.*) decided before the last entry: .*", r"\1 decidió antes del último registro: su decisión no lo cubre")]]


def _say(text: str, language: str) -> str:
    if language == "es":
        for pattern, other in ES:
            if pattern.match(text):
                return _clean(pattern.sub(other, text))
    return _clean(text)


def _clean(x, n: int = 300) -> str:
    """Text from the agent goes to a page that a person reads: one line, no page marks."""
    s = " ".join(str(x).split())
    s = "".join("\ufffd" if unicodedata.category(c) in ("Cc", "Cf", "Cn", "Co", "Cs") else c for c in s)      # invisible, or it turns the text around
    for c in "\\`*_[]<>|#!":
        s = s.replace(c, "\\" + c)
    return s[:n] + ("…" if len(s) > n else "")


def _value(x) -> str:
    return _clean(json.dumps(x, ensure_ascii=False))


def sheet(v: dict, report, language: str = "en") -> str:
    w, rec, one, two = W[language], v["record"], v["steps"], v["tests"]
    rec = rec if isinstance(rec, dict) else {}
    n = len(rec["steps"]) if isinstance(rec.get("steps"), list) else 0
    t = ["# " + w["title"], "", "**%s.** *(%s)*" % (w[v["recommendation"]], w["derived"]), "", w["legend"], "",
         "- %s: %s *(%s)*" % (w["task"], _clean(rec.get("task", "?")), w["declared"]), "- %s: %s *(%s)*" % (w["agent"], _clean(rec.get("agent", "?")), w["declared"]), "",
         "| | |", "|---|---|", "| %s | %s (%d %s) *(%s)* |" % (w["q1"], w[one["verdict"]], n, w["steps"], w["measured"]),
         "| %s | %s (%d/%d %s) *(%s)* |" % (w["q2"], w[two["verdict"]], two["passed"], two["total"], w["cases"], w["measured"])]
    t += ["", *["- %s *(%s)*" % (w[k] % two[k], w[z]) for k, z in (("compared", "measured"), ("excluded", "declared")) if two.get(k)]] if two.get("compared") or two.get("excluded") else []
    found = ["- " + _say(p, language) for p in one["problems"]]
    for x in two["counterexamples"]:
        got = _value(x["got"]["value"]) if "value" in x["got"] else "%s (%s)" % (w["error"], _clean(x["got"].get("error", "?")))
        found.append("- **%s** (%s): %s %s, %s **%s**; %s **%s**. %s" % (_clean(x["id"]), w[x["kind"]], w["input"], _value(x["input"]), w["expected"], _value(x["expected"]), w["got"], got, _clean(x["why"])))
    if found:
        t += ["", "## %s *(%s)*" % (w["found"], w["measured"]), "", *found]
    if one.get("deleted"):
        t += ["", "**%s:** %s" % (w["deleted"], _clean(", ".join(one["deleted"]), 600))]
    if v.get("adapter"):
        t += ["", w["adapter"] + "."]
    t += ["", "## %s *(%s)*" % (w["how"], w["declared"]), ""]
    if v.get("context") is None:
        t.append(w["nocontext"])
    for x in v.get("context") or []:
        said = "" if x["says"] is None else _clean(x["says"], 600) + " — "
        name = " `%s`" % "".join("?" if c in "`|<>" or not c.isprintable() else c for c in x["evidence"]) if x["evidence"] else ""
        t.append("- **%s:** %s*%s*%s" % (w[x["field"]], said, w[x["state"]], name))
    if v.get("context") is not None:
        t += ["", w["howlimit"]]
    unknown = [*one["unknown"], *two["unknown"], *v["unknown"]]
    if unknown:
        t += ["", "## " + w["unknown"], "", *["- " + _say(x, language) for x in unknown]]
    t += ["", "## " + w["decision"], ""]
    if report is None or not (report.decisions or report.reasons):
        t.append(w["none"])
    else:
        t.append("**%s.**" % w[report.result])
        t += ["- %s: «%s», %s %s" % (w["ACCEPTED" if d["decision"] == "accept" else "REJECTED"], _clean(d["reason"]), w["signed"], _clean(d["person"])) for d in report.decisions]
        if report.result not in ("ACCEPTED", "REJECTED"):
            t += ["- " + _say(x, language) for x in report.reasons]
    return "\n".join([*t, "", "## " + w["limits"], "", *["- " + x for x in w["l"]], "", "`%s`" % v["head"], ""])


def altered(reasons: list, language: str = "en") -> str:
    """The page of a review that no longer holds. It repeats nothing from it: its content cannot be trusted."""
    es = language == "es"
    return "\n".join(["# " + W[language]["title"], "", "**%s**" % ("La revisión está alterada: no vale." if es else "The review was altered: it is not valid."), "",
                      *["- " + _say(x, language) for x in reasons], ""])
