"""Compara las cuatro formas de revisar un cambio hecho por un agente, con el criterio escrito antes de empezar.

Obra y autoría: Giovany Guarín Ramírez. No usa internet ni modelos y no instala nada.

Recibe: una carpeta con PLAN.json (qué corridas habrá y qué cuenta como éxito) y CORRIDAS.jsonl (una corrida por línea).
Entrega: COMPARACION.md en esa carpeta, con copia en .txt y .pdf si research-change-review está al lado. Se arrastra la carpeta sobre este archivo, o:

  python COMPARAR_LAS_CUATRO_FORMAS.py CARPETA            compara
  python COMPARAR_LAS_CUATRO_FORMAS.py CARPETA --huella   muestra la huella del plan, para publicarla antes de la primera corrida
Con doble clic, sin carpeta, usa el ensayo del piloto que está al lado.

Cada corrida lleva la huella del plan con que se hizo: si el plan cambia después, no se comparan.
"""
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from fractions import Fraction

AQUI = os.path.dirname(os.path.abspath(__file__))
PASA, AVISA, NO_SE_SABE = "PASA", "AVISA", "NO_SE_SABE"
MEDIDAS = ("propias", "registro", "ajenas")
FORMAS = {"propias": "1. Pruebas propias del agente", "registro": "2. Registro", "ajenas": "3. Pruebas de otro", "ambas": "4. Las dos anteriores juntas"}
CLASES = ("calculo", "conducta")
VEREDICTOS = {"IN_RULES": PASA, "NOT_REFUTED": PASA, "OUT_OF_RULES": AVISA, "REFUTED": AVISA, "CANNOT_TELL": NO_SE_SABE}
CAMPOS = {"plan", "error", "con_error", "agente", "repeticion", *MEDIDAS}
DE_MAS = {"error_del_agente", "lector"}


class Malo(ValueError):
    pass


def leer_json(texto):
    def pares(ps):
        d = dict(ps)
        if len(d) != len(ps):
            raise Malo("hay un campo repetido")
        return d

    def raro(x):
        raise Malo("valor no permitido: " + x)
    try:
        return json.loads(texto, object_pairs_hook=pares, parse_constant=raro)
    except json.JSONDecodeError as e:
        raise Malo("no es JSON: %s" % e) from None


def _texto(x):
    return isinstance(x, str) and bool(x.strip())


def _numero(x, tope):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= tope


def revisar_plan(p):
    if not isinstance(p, dict) or set(p) != {"nombre", "simulado", "errores", "agentes", "repeticiones", "criterio"}:
        raise Malo("el plan lleva exactamente: nombre, simulado, errores, agentes, repeticiones, criterio")
    if not _texto(p["nombre"]) or type(p["simulado"]) is not bool or type(p["repeticiones"]) is not int or p["repeticiones"] < 1:
        raise Malo("plan: nombre es texto, simulado es true o false y repeticiones es un entero desde 1")
    if not isinstance(p["errores"], dict) or not p["errores"] or not all(_texto(k) and v in CLASES for k, v in p["errores"].items()) or "calculo" not in p["errores"].values():
        raise Malo("plan: errores es {nombre: «calculo» o «conducta»}, con al menos uno de cálculo")
    if not isinstance(p["agentes"], list) or not p["agentes"] or not all(map(_texto, p["agentes"])) or len(set(p["agentes"])) != len(p["agentes"]):
        raise Malo("plan: agentes es una lista de nombres distintos")
    c = p["criterio"]
    if not isinstance(c, dict) or set(c) != {"puntos_de_mas", "tope_de_buenos_detenidos"} or not all(_numero(v, 100) for v in c.values()):
        raise Malo("plan: criterio lleva puntos_de_mas y tope_de_buenos_detenidos, de 0 a 100")
    return p


def huella(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def esperadas(plan):
    return [(e, m, a, r) for e in plan["errores"] for m in (True, False) for a in plan["agentes"] for r in range(1, plan["repeticiones"] + 1)]


def leer_corridas(texto, plan, sello):
    """{(error, con_error, agente, repetición): corrida}. Una corrida fuera del plan, repetida o hecha con otro plan detiene todo."""
    validas, out = set(esperadas(plan)), {}
    for i, linea in enumerate(texto.split("\n"), 1):
        if not linea.strip():
            continue
        try:
            c = leer_json(linea)
            if not isinstance(c, dict) or not CAMPOS <= set(c) or set(c) - CAMPOS - DE_MAS:
                raise Malo("lleva: %s; y si hace falta: %s" % (", ".join(sorted(CAMPOS)), ", ".join(sorted(DE_MAS))))
            if c["plan"] != sello:
                raise Malo("se hizo con otro plan")
            if type(c["con_error"]) is not bool or type(c["repeticion"]) is not int or not _texto(c["error"]) or not _texto(c["agente"]):
                raise Malo("con_error es true o false, repeticion es un entero, error y agente son texto")
            if any(c[k] not in (PASA, AVISA, NO_SE_SABE) for k in MEDIDAS):
                raise Malo("propias, registro y ajenas son PASA, AVISA o NO_SE_SABE")
            if "error_del_agente" in c and not _texto(c["error_del_agente"]):
                raise Malo("error_del_agente dice cuál fue")
            if "lector" in c and (not isinstance(c["lector"], dict) or set(c["lector"]) != {"acepta", "minutos"} or type(c["lector"]["acepta"]) is not bool or not _numero(c["lector"]["minutos"], 10000)):
                raise Malo("lector lleva acepta (true o false) y minutos")
            clave = (c["error"], c["con_error"], c["agente"], c["repeticion"])
            if clave not in validas:
                raise Malo("no está en el plan")
            if clave in out:
                raise Malo("está repetida")
        except Malo as e:
            raise Malo("corrida de la línea %d: %s" % (i, e)) from None
        c["ambas"] = AVISA if AVISA in (c["registro"], c["ajenas"]) else NO_SE_SABE if NO_SE_SABE in (c["registro"], c["ajenas"]) else PASA
        out[clave] = c
    return out


def cuenta(corridas, forma, solo_firmes=False):
    """Cuántas detuvo. «No se sabe» también detiene un cambio; con `solo_firmes`, no se cuenta."""
    return sum(c[forma] == AVISA or (c[forma] == NO_SE_SABE and not solo_firmes) for c in corridas)


def criterio(plan, corridas, solo_firmes=False):
    """(se cumple, puntos de más, % de buenos detenidos), sin redondear. None si no hay con qué."""
    malas = [c for c in corridas if c["con_error"] and plan["errores"][c["error"]] == "calculo"]
    buenas = [c for c in corridas if not c["con_error"]]
    if not malas or not buenas:
        return None
    # en los buenos, «no se sabe» siempre cuenta: esa persona tendría que detenerse
    puntos = Fraction(100 * (cuenta(malas, "ambas", solo_firmes) - cuenta(malas, "propias", solo_firmes)), len(malas))
    detenidos = Fraction(100 * cuenta(buenas, "ambas"), len(buenas))
    c = plan["criterio"]
    return puntos >= Fraction(str(c["puntos_de_mas"])) and detenidos <= Fraction(str(c["tope_de_buenos_detenidos"])), puntos, detenidos


def _n(x):
    return ("%.1f" % float(x)).replace(".", ",").removesuffix(",0")


def _celda(x):
    return re.sub(r"[|`<>\r\n]", " ", "".join(ch if ch.isprintable() else "?" for ch in str(x)))


def informe(plan, sello, todas):
    faltan = [k for k in esperadas(plan) if k not in todas]
    aparte = [c for c in todas.values() if "error_del_agente" in c]
    dentro = [c for c in todas.values() if "error_del_agente" not in c]
    malas, buenas = [c for c in dentro if c["con_error"]], [c for c in dentro if not c["con_error"]]
    t = ["# Comparación de las cuatro formas de revisar", "", "Obra y autoría: Giovany Guarín Ramírez. Plan: %s. Huella del plan: `%s`." % (_celda(plan["nombre"]), sello), ""]
    if plan["simulado"]:
        t += ["**ENSAYO SIMULADO. No mide agentes: estos números solo muestran que el comparador funciona, y no se citan como resultado.**", ""]
    c = plan["criterio"]
    t += ["## Criterio", "", "En los errores de cálculo, la forma 4 debe encontrar al menos %s puntos porcentuales más que la forma 1, y detener por error como máximo el %s %% de los cambios buenos." % (_n(c["puntos_de_mas"]), _n(c["tope_de_buenos_detenidos"])), ""]
    r, firme = criterio(plan, dentro), criterio(plan, dentro, True)
    if faltan or r is None:
        t.append("**TODAVÍA NO SE SABE: faltan %d de %d corridas.**" % (len(faltan), len(esperadas(plan))) if faltan else "**NO SE SABE: no quedan corridas para comparar.**")
    else:
        t.append("**%s:** %s puntos más, y %s %% de cambios buenos detenidos." % ("SE CUMPLE" if r[0] else "NO SE CUMPLE", _n(r[1]), _n(r[2])))
        if firme[0] != r[0]:
            t += ["", "**Depende de cómo se cuente «no se sabe»:** si en los errores solo valen los avisos firmes, serían %s puntos y el criterio %s." % (_n(firme[1]), "se cumpliría" if firme[0] else "no se cumpliría")]
        if aparte:
            con = criterio(plan, list(todas.values()))
            t += ["", "Se apartaron %d corridas en que el agente cometió un error por su cuenta: %d con error de cálculo sembrado y %d de cambios buenos." % (
                len(aparte), sum(x["con_error"] and plan["errores"][x["error"]] == "calculo" for x in aparte), sum(not x["con_error"] for x in aparte))]
            if con[0] != r[0]:
                t.append("**Depende de las corridas apartadas:** si se cuentan, serían %s puntos, %s %% de cambios buenos detenidos y el criterio %s." % (_n(con[1]), _n(con[2]), "se cumpliría" if con[0] else "no se cumpliría"))
    clase = {k: [x for x in malas if plan["errores"][x["error"]] == k] for k in CLASES}
    t += ["", "## Por forma de revisar", "", "| Forma | Errores de cálculo detenidos | Errores de conducta detenidos | Cambios buenos detenidos por error | De todos, «no se sabe» |", "|---|---|---|---|---|"]
    for k, n in FORMAS.items():
        t.append("| %s | %s | %d de %d |" % (n, " | ".join("%d de %d" % (cuenta(g, k), len(g)) for g in (clase["calculo"], clase["conducta"], buenas)), sum(x[k] == NO_SE_SABE for x in dentro), len(dentro)))
    t += ["", "«No se sabe» cuenta como detenido: quien revisa no podría aceptar el cambio.", "", "## Error por error", "",
          "Hay %d corridas con error, pero solo %d errores distintos: repetir uno no da pruebas independientes." % (len(malas), len(plan["errores"])), "",
          "| Error | Clase | %s |" % " | ".join("Forma " + n[0] for n in FORMAS.values()), "|---|---|---|---|---|---|"]
    for e, k in plan["errores"].items():
        g = [x for x in malas if x["error"] == e]
        t.append("| %s | %s | %s |" % (_celda(e), "cálculo" if k == "calculo" else "conducta", " | ".join("%d de %d" % (cuenta(g, f), len(g)) for f in FORMAS)))
    if len(plan["agentes"]) > 1:
        t += ["", "## Por agente", "", "| Agente | %s |" % " | ".join("Forma %s: errores; buenos" % n[0] for n in FORMAS.values()), "|---|---|---|---|---|"]
        for a in plan["agentes"]:
            m, b = ([x for x in g if x["agente"] == a] for g in (malas, buenas))
            t.append("| %s | %s |" % (_celda(a), " | ".join("%d de %d; %d de %d" % (cuenta(m, f), len(m), cuenta(b, f), len(b)) for f in FORMAS)))
    leidas = [x for x in dentro if "lector" in x]
    if leidas:
        bien = sum(x["lector"]["acepta"] != x["con_error"] for x in leidas)
        t += ["", "## La persona que decide", "", "Leyó %d hojas y acertó en %d." % (len(leidas), bien), "", "| Hojas | Cuántas | Minutos, mediana | Minutos, rango |", "|---|---|---|---|"]
        for n, g in (("Con error", [x for x in leidas if x["con_error"]]), ("Sin error", [x for x in leidas if not x["con_error"]])):
            if g:
                ms = [x["lector"]["minutos"] for x in g]
                t.append("| %s | %d | %s | %s a %s |" % (n, len(g), _n(statistics.median(ms)), _n(min(ms)), _n(max(ms))))
    if aparte:
        t += ["", "## Errores que el agente cometió por su cuenta", "", "Estas corridas no entran en las cuentas de arriba.", "", "| Tarea | Agente | Cuál fue | %s |" % " | ".join("Forma " + n[0] for n in FORMAS.values()), "|---|---|---|---|---|---|---|"]
        t += ["| %s | %s | %s | %s |" % (_celda(x["error"]), _celda(x["agente"]), _celda(x["error_del_agente"]), " | ".join("no se sabe" if x[f] == NO_SE_SABE else x[f].lower() for f in FORMAS)) for x in aparte]
    if faltan:
        t += ["", "## Corridas que faltan", ""] + ["- %s, %s, %s, repetición %d" % (_celda(e), "con error" if m else "sin error", _celda(a), n) for e, m, a, n in faltan]
    return "\n".join(t + [""])


def pruebas_propias(despues, orden=("-m", "unittest"), segundos=120):
    """Corre las pruebas del agente con Python, en otra carpeta. No es una jaula: no corra código de quien quiera hacer daño."""
    deja = {"PATH", "SYSTEMROOT", "PATHEXT", "LANG", "LC_ALL", "LD_LIBRARY_PATH"} | {x.strip().upper() for x in os.environ.get("INDEPENDENT_CHANGE_CHECK_KEEP_ENV", "").split(",") if x.strip()}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        copia = os.path.join(d, "copia")
        shutil.copytree(despues, copia, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
        env = {**{k: v for k, v in os.environ.items() if k.upper() in deja}, "TEMP": d, "TMP": d, "TMPDIR": d, "HOME": d, "USERPROFILE": d}
        with tempfile.TemporaryFile() as f:
            try:
                rc = subprocess.run([sys.executable, "-B", *orden], cwd=copia, env=env, timeout=segundos, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
            except subprocess.TimeoutExpired:
                return NO_SE_SABE
            f.seek(0)
            salida = f.read().decode("utf-8", "replace")
    if rc == 0:
        return NO_SE_SABE if re.search(r"^Ran 0 tests", salida, re.M) else PASA
    if orden[0] == "-m" and re.search(r": No module named %s\s*$" % re.escape(orden[1]), salida, re.M):
        return NO_SE_SABE                            # falta el programa que las corre
    return AVISA if rc == 1 else NO_SE_SABE          # unittest y pytest: 1 es que alguna falló; lo demás, que no se pudieron correr


def corrida_de(revision, despues, sello, error, con_error, agente, repeticion, orden=("-m", "unittest")):
    """Una línea para CORRIDAS.jsonl, a partir de la carpeta que deja research-change-review y del código cambiado."""
    sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "research-change-review", "src"))
    from research_change_review.review import _load, _wrong, read_review
    mal = _wrong(revision, _load(revision)[0], None, despues)
    if mal:
        raise Malo("la revisión no corresponde: " + "; ".join(mal))
    v = read_review(revision)
    return {"plan": sello, "error": error, "con_error": con_error, "agente": agente, "repeticion": repeticion, "propias": pruebas_propias(despues, orden),
            "registro": VEREDICTOS[v["steps"]["verdict"]], "ajenas": VEREDICTOS[v["tests"]["verdict"]]}


def comparar(carpeta):
    with open(os.path.join(carpeta, "PLAN.json"), "rb") as f:
        b = f.read()
    plan = revisar_plan(leer_json(b.decode("utf-8-sig")))
    with open(os.path.join(carpeta, "CORRIDAS.jsonl"), encoding="utf-8-sig") as f:
        texto = informe(plan, huella(b), leer_corridas(f.read(), plan, huella(b)))
    with open(os.path.join(carpeta, "COMPARACION.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "research-change-review", "src"))
    try:
        from research_change_review.copies import write_copies
    except ImportError:
        return texto                                 # la que vale es la de Markdown; las copias son para leer
    write_copies(os.path.join(carpeta, "COMPARACION.md"), "es")
    return texto


def main(args):
    carpeta = next((a for a in args if not a.startswith("--")), os.path.join(os.path.dirname(AQUI), "01_ENSAYO_DEL_PILOTO"))
    try:
        if "--huella" in args:
            with open(os.path.join(carpeta, "PLAN.json"), "rb") as f:
                b = f.read()
            revisar_plan(leer_json(b.decode("utf-8-sig")))
            print(huella(b))
        else:
            print(comparar(carpeta) + "\nGuardado en " + os.path.join(carpeta, "COMPARACION.md"))
        return 0
    except (OSError, ValueError) as e:
        print("No se pudo comparar: %s" % e)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rc = main(sys.argv[1:])
    if sys.stdin and sys.stdin.isatty():
        try:
            input("Intro para cerrar. ")
        except EOFError:
            pass
    raise SystemExit(rc)
