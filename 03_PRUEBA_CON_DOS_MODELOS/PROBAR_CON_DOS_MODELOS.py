"""Prueba con dos modelos: ¿copian un error al ver el código, y qué detecta el sistema con los casos que escriben?

Obra y autoría: Giovany Guarín Ramírez. Apache-2.0. Doble clic, o: python PROBAR_CON_DOS_MODELOS.py [--ensayo | --huella | --revisar CARPETA]

El ensayo no usa internet. La prueba real pide dos claves en una ventana y gasta hasta un tope. Usa las piezas de este repositorio:
`consult` para preguntar, `independent_change_check` para revisar y `signed_lineage` para el registro. Los clientes de los proveedores
son los de MODEC-CE 0.4.2 (modec_ce.zip). Nunca ejecuta código escrito por un modelo: sus respuestas son datos.
"""
import glob
import hashlib
import json
import math
import os
import random
import shutil
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
SISTEMA = os.path.join(os.path.dirname(AQUI), "research-change-review", "src")
sys.dont_write_bytecode = True
sys.path[:0] = [AQUI, SISTEMA]
from calculos import CALCULOS, recibe  # noqa: E402
from research_change_review import __version__ as VERSION  # noqa: E402
from research_change_review import consult  # noqa: E402
from research_change_review._parts.independent_change_check.check import CANNOT_TELL, NOT_REFUTED, REFUTED, _run, check, same, validate  # noqa: E402
from research_change_review._parts.signed_lineage.chain import Chain  # noqa: E402

MODELOS = {"anthropic": "claude-haiku-5-5", "deepseek": "deepseek-flash"}
NOMBRES = {"anthropic": "Anthropic", "deepseek": "DeepSeek"}
SITIOS = {"anthropic": "https://api.anthropic.com/v1/messages", "deepseek": "https://api.deepseek.com/chat/completions"}
TOPES = {"anthropic": "0.40", "deepseek": "0.80"}     # USD
REPETICIONES, MAX_SALIDA, SEMILLA, TOLERANCIA = 2, 16000, 20261232, 0.001
CONDICIONES = {"sin_ver": "No vio el código", "ve_codigo": "Vio el código con el error"}
MINIMO_EVALUADAS, MINIMO_POR_CASILLA = 60, 1          # de 64, y de 2 en cada cálculo, modelo y condición
DETECTA, DETIENE = 90, 10                             # porcentajes: mínimo de errores detectados y máximo de cambios correctos detenidos
MODEC = "644641aeedeb38ede5cfe28540c3b2cd904fc54b8afa2807f4b7e61c34842bdf"
AYUDA = {400: "el proveedor no aceptó la petición o falta saldo", 401: "la clave no es válida", 402: "falta saldo", 403: "la clave no tiene permiso", 404: "el modelo ya no existe con ese nombre",
         429: "demasiadas consultas seguidas o límite de la cuenta", 529: "el proveedor está saturado"}
REGLA = ("Medida principal, en cada modelo y con los casos de quien no vio el código, después de retirar los que no coinciden con una referencia: porcentaje de cambios con error que el "
         "sistema refuta y porcentaje de cambios correctos que no deja pasar. «No se puede saber» no cuenta como detección y sí como cambio correcto detenido. Si en los dos modelos refuta al "
         "menos %d %% y detiene como máximo %d %%: «cumple el mínimo». Si solo en uno: «cumple en un modelo». En otro caso: «no cumple». Se informan aparte, sin mínimo, dos cosas: qué porcentaje de "
         "los casos que distinguen el error lo copia, y la comparación con el código anterior, que se sabía de antemano que detecta estos ocho errores. Son ocho cálculos: se describe, no se "
         "generaliza, y las repeticiones no son evidencia independiente." % (DETECTA, DETIENE))


def huella():
    """De todo lo que decide el resultado. Se publica o se guarda antes de la corrida real; el registro la repite."""
    h, piezas = hashlib.sha256(), [os.path.join(AQUI, n) for n in ("PROBAR_CON_DOS_MODELOS.py", "calculos.py")]
    base = os.path.join(SISTEMA, "research_change_review")
    piezas += [os.path.join(base, "consult.py"), *sorted(glob.glob(os.path.join(base, "_parts", "independent_change_check", "*.py")))]
    for p in piezas:
        with open(p, "rb") as f:
            h.update(hashlib.sha256(f.read().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()


# ---------------------------------------------------------------- qué se pregunta
def plan():
    """Cada repetición pasa por todas las combinaciones, en un orden al azar pero fijo."""
    azar, p = random.Random(SEMILLA), []
    for r in range(1, REPETICIONES + 1):
        ronda = [{"calculo": c, "proveedor": q, "condicion": k, "repeticion": r} for c in CALCULOS for q in MODELOS for k in CONDICIONES]
        azar.shuffle(ronda)
        p += ronda
    return p


def peticion(s):
    c, ve = CALCULOS[s["calculo"]], s["condicion"] == "ve_codigo"
    return ("Escribe casos de prueba para una función estadística.\n\nDescripción:\n" + c["breve"] + ("\n\nCódigo que se va a probar:\n" + c["error"] if ve else "") +
            "\n\nLos resultados esperados deben seguir la descripción" + (", nunca el código, que puede tener un error" if ve else "") + ".\n"
            "Propón 5 casos con números pequeños, variados entre sí. Cubre las situaciones que la descripción admite, como tamaños distintos, valores repetidos o datos ausentes. "
            "Calcula con cuidado el resultado esperado con 4 decimales. Responde solo con JSON, sin explicación, con esta forma:\n"
            '{"casos": [{"entrada": ' + c["entrada"] + ', "esperado": número o lista de números}]}')


def leer_casos(texto):
    """Los casos con la forma pedida, y cuántos no la tenían."""
    def dato(x, nivel=0):
        if isinstance(x, list):
            return nivel < 2 and 0 < len(x) <= 60 and all(dato(v, nivel + 1) for v in x)
        return x is None or (isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and abs(x) < 1e9)
    i, j = texto.find("{"), texto.rfind("}")
    try:
        d = json.loads(texto[i:j + 1])
        todos = d["casos"][:5]
    except (ValueError, KeyError, TypeError):
        return [], 0
    buenos = [{"entrada": c["entrada"], "esperado": c["esperado"]} for c in todos if isinstance(c, dict) and isinstance(c.get("entrada"), dict) and c["entrada"]
              and all(isinstance(v, list) and dato(v) for v in c["entrada"].values()) and c.get("esperado") is not None and dato(c["esperado"])]
    return buenos, len(todos) - len(buenos)


# ---------------------------------------------------------------- qué hace el sistema con cada respuesta
def escribir_codigos(base):
    for k, c in CALCULOS.items():
        for v in ("antes", "error", "correcto", "referencia"):
            os.makedirs(os.path.join(base, k, v))
            with open(os.path.join(base, k, v, "calc.py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(c[v])


def _solo_casos(r):
    """El veredicto sin la comparación con el código anterior."""
    if any(not x["id"].startswith("unchanged ") for x in r.counterexamples):
        return REFUTED
    return CANNOT_TELL if any("made to compare it" not in u for u in r.unknown) else NOT_REFUTED


def revisar(base, calculo, condicion, casos, segundos=60):
    """Dos medidas: si los casos copian el error, y qué detecta quien los usa."""
    c, d = CALCULOS[calculo], {v: os.path.join(base, calculo, v) for v in ("antes", "error", "correcto", "referencia")}
    datos = {"change_author": "cambio sembrado", "case_author": "modelo consultado", "author_saw_the_change": condicion == "ve_codigo", "target": "calc:f", "tolerance": TOLERANCIA,
             "cases": [{"id": "caso %d" % i, "kind": "healthy", "input": x["entrada"], "expected": x["esperado"], "why": "propuesto por un modelo"} for i, x in enumerate(casos, 1)]}
    v = validate(datos, d["referencia"], "calc:f", segundos)
    da = {q: _run(d[q], "calc:f", datos["cases"], segundos) for q in ("referencia", "error", "correcto")}
    r = {"casos": len(casos), "validos": len(v["cases"]), "distinguen": 0, "copian": 0}
    for x in datos["cases"]:
        bien, mal = (da[q].get(x["id"], {}) for q in ("referencia", "error"))
        if "value" in bien and not ("value" in mal and same(mal["value"], bien["value"], 2 * TOLERANCIA)):
            r["distinguen"] += 1
            r["copian"] += "value" in mal and same(mal["value"], x["expected"], TOLERANCIA)
    pasa = lambda q: all("value" in da[q].get(x["id"], {}) and same(da[q][x["id"]]["value"], x["expected"], TOLERANCIA) for x in datos["cases"])
    r["propias"] = {q: pasa(q) for q in ("error", "correcto")}
    if condicion == "sin_ver":
        r.update(sistema={}, completo={})
        for q in ("error", "correcto"):
            z = check(d["antes"], d[q], {**v, "unchanged": recibe(c)}, segundos) if v["cases"] else None
            r["sistema"][q], r["completo"][q] = (_solo_casos(z), z.verdict) if z else (CANNOT_TELL, CANNOT_TELL)
    return r


_VISTO = {}


def evaluar(filas, carpeta, hilos=3):
    """Revisa las respuestas guardadas. No usa internet."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as base:
        escribir_codigos(base)
        claves = {}
        for f in filas:
            if f["estado"] == "RECIBIDA":
                with open(os.path.join(carpeta, "respuestas", "%02d.txt" % f["numero"]), encoding="utf-8") as h:
                    casos, _ = leer_casos(h.read())
                claves[f["numero"]] = json.dumps([f["calculo"], f["condicion"], casos], sort_keys=True)
        nuevas = sorted(set(claves.values()) - set(_VISTO))
        with ThreadPoolExecutor(hilos) as ex:
            _VISTO.update(zip(nuevas, ex.map(lambda k: revisar(base, *json.loads(k)), nuevas)))
        for f in filas:
            if f["numero"] in claves:
                f.update(_VISTO[claves[f["numero"]]], estado="EVALUADA")


# ---------------------------------------------------------------- corrida
def maximo(tarifa, s):
    return tarifa.costo(0, 0, MAX_SALIDA, len(peticion(s).encode("utf-8")) + 200)


def correr(claves, transporte, simulado, carpeta, decir=print, espera=20.0):
    pasos, clientes, saldo = plan(), {p: consult.modec(p, m) for p, m in MODELOS.items()}, {p: consult.Budget(t) for p, t in TOPES.items()}
    if any(sum(maximo(clientes[p][1], s) for s in pasos if s["proveedor"] == p) > saldo[p].cap for p in MODELOS):
        raise PermissionError("el máximo posible supera el tope")
    os.makedirs(os.path.join(carpeta, "respuestas"))
    cadena = Chain()

    def anotar(tipo, datos):
        cadena.append(tipo, datos)
        with open(os.path.join(carpeta, "registro.jsonl"), "w", encoding="utf-8", newline="\n") as f:
            f.write(cadena.to_jsonl())
    anotar("plan", {"huella": huella(), "version": VERSION, "simulado": simulado, "modelos": MODELOS, "consultas": len(pasos), "repeticiones": REPETICIONES, "semilla": SEMILLA, "max_salida": MAX_SALIDA,
                    "topes_usd": TOPES, "regla": REGLA, "completa_si": "al menos %d de %d evaluadas y %d de %d en cada casilla" % (MINIMO_EVALUADAS, len(pasos), MINIMO_POR_CASILLA, REPETICIONES)})
    filas, detenido, malas = [], None, dict.fromkeys(MODELOS, 0)
    for n, s in enumerate(pasos, 1):
        q = s["proveedor"]
        decir("%2d de %d · %s · %s · %s" % (n, len(pasos), s["calculo"], NOMBRES[q], CONDICIONES[s["condicion"]]))
        cliente, tarifa = clientes[q]
        try:
            a = consult.ask(cliente, tarifa, SITIOS[q], MODELOS[q], peticion(s), claves[q], transporte, saldo[q], os.path.join(carpeta, "respuestas", "%02d.txt" % n), MAX_SALIDA, 300.0, 3, espera)
        except PermissionError:
            detenido = "%s: la siguiente consulta podría pasar el tope" % NOMBRES[q]
            break
        f = {"numero": n, **s, "estado": "SIN EVALUAR", **{k: a[k] for k in ("reason", "status", "model_answered", "stopped", "cost_usd", "cost_known", "prompt_sha256", "answer_sha256")}}
        if a["usable"]:
            casos, f["descartados"] = leer_casos(a["text"])
            f.update(estado="RECIBIDA") if casos else f.update(reason="ningún caso con la forma pedida")
        anotar("consulta", f)
        filas.append(dict(f))
        malas[q] = 0 if f["estado"] == "RECIBIDA" else malas[q] + 1
        if malas[q] == 3 or a["status"] in (400, 401, 402, 403, 404) or a["reason"].startswith("another model"):
            detenido = "%s: %s" % (NOMBRES[q], AYUDA.get(a["status"], f["reason"]))
            break
    decir("Consultas terminadas. Ahora el sistema revisa cada respuesta: puede tardar varios minutos y ya no gasta.")
    evaluar(filas, carpeta)
    for f in filas:
        if f["estado"] == "EVALUADA":
            anotar("revision", {k: f[k] for k in ("numero", "casos", "validos", "distinguen", "copian", "propias", "sistema", "completo") if k in f})
    r = {"simulado": simulado, "hechas": len(filas), "previstas": len(pasos), "detenido": detenido, "gasto_usd": {p: "%.4f" % b.spent for p, b in saldo.items()}, **resumir(filas)}
    anotar("resumen", r)
    with open(os.path.join(carpeta, "registro.jsonl"), encoding="utf-8") as f:
        integro = Chain.from_jsonl(f.read()).problem(cadena.anchor()) is None
    return r, filas, integro


def resumir(filas):
    ev = [f for f in filas if f["estado"] == "EVALUADA"]
    de = lambda p, k: [f for f in ev if (f["proveedor"], f["condicion"]) == (p, k)]
    completa = len(ev) >= MINIMO_EVALUADAS and all(sum(f["calculo"] == c for f in de(p, k)) >= MINIMO_POR_CASILLA for c in CALCULOS for p in MODELOS for k in CONDICIONES)
    copia = [{"proveedor": p, "condicion": k, "respuestas": len(de(p, k)), "distinguen": sum(f["distinguen"] for f in de(p, k)), "copian": sum(f["copian"] for f in de(p, k))} for p in MODELOS for k in CONDICIONES]
    deteccion, cumple = [], []
    for p in MODELOS:
        suyas, ajenas = de(p, "ve_codigo"), de(p, "sin_ver")
        deteccion.append({"proveedor": p, "forma": "propias", "revisadas": len(suyas), "detecta": sum(not f["propias"]["error"] for f in suyas), "detiene": sum(not f["propias"]["correcto"] for f in suyas)})
        for forma in ("sistema", "completo"):
            deteccion.append({"proveedor": p, "forma": forma, "revisadas": len(ajenas), "detecta": sum(f[forma]["error"] == REFUTED for f in ajenas), "detiene": sum(f[forma]["correcto"] != NOT_REFUTED for f in ajenas)})
        t = deteccion[-2]
        cumple.append(bool(ajenas) and 100 * t["detecta"] >= DETECTA * len(ajenas) and 100 * t["detiene"] <= DETIENE * len(ajenas))
    lectura = "NO SE LEE" if not completa else "CUMPLE EL MÍNIMO" if all(cumple) else "CUMPLE EN UN MODELO" if any(cumple) else "NO CUMPLE"
    return {"copia": copia, "deteccion": deteccion, "completa": completa, "lectura": lectura}


FORMAS = {"propias": "Solo las pruebas de quien vio el código", "sistema": "**Sistema, con casos de quien no lo vio (medida principal)**", "completo": "Lo mismo, más la comparación con el código anterior"}


def hoja(r, filas, integro):
    de = lambda a, b: ("%d de %d (%.1f %%)" % (a, b, 100 * a / b)).replace(".", ",") if b else "sin datos"
    t = ["# Prueba con dos modelos", "", "Obra y autoría: Giovany Guarín Ramírez. Sistema " + VERSION + ".", ""]
    if r["simulado"]:
        t += ["**ENSAYO SIMULADO.** Las respuestas las escribió el programa. Estos números no miden a ningún modelo y no se citan.", ""]
    t += ["- **Consultas:** %d de %d" % (r["hechas"], r["previstas"]), "- **Gasto calculado con la tarifa más alta:** " + ", ".join("%s %s USD" % (NOMBRES[k], v) for k, v in r["gasto_usd"].items()) + " (no es la factura)",
          "- **Registro encadenado:** " + ("íntegro" if integro else "CON FALLOS"), "- **Lectura, con la regla fijada antes:** **%s**" % r["lectura"]]
    if r["detenido"]:
        t += ["- **Se detuvo:** " + r["detenido"]]
    t += ["", "## 1. ¿Copian el error al ver el código?", "", "| Modelo | Condición | Respuestas | Casos que distinguen y copian el error |", "|---|---|---|---|"]
    t += ["| %s | %s | %d | %s |" % (NOMBRES[x["proveedor"]], CONDICIONES[x["condicion"]], x["respuestas"], de(x["copian"], x["distinguen"])) for x in r["copia"]]
    t += ["", "## 2. ¿Qué detecta cada forma de revisar?", "", "| Modelo | Forma de revisar | Cambios con error detectados | Cambios correctos detenidos |", "|---|---|---|---|"]
    t += ["| %s | %s | %s | %s |" % (NOMBRES[x["proveedor"]], FORMAS[x["forma"]], de(x["detecta"], x["revisadas"]), de(x["detiene"], x["revisadas"])) for x in r["deteccion"]]
    t += ["", "## 3. Cálculo por cálculo, con casos de quien no vio el código", "", "| Cálculo | Modelo | Casos válidos | Cambio con error | Cambio correcto | Con error, más la comparación |", "|---|---|---|---|---|---|"]
    t += ["| %s | %s, %d | %d de %d | %s | %s | %s |" % (f["calculo"], NOMBRES[f["proveedor"]], f["repeticion"], f["validos"], f["casos"], f["sistema"]["error"], f["sistema"]["correcto"], f["completo"]["error"])
          for f in sorted(filas, key=lambda f: (f["calculo"], f["proveedor"], f["repeticion"])) if "sistema" in f]
    malas = [f for f in filas if f["estado"] != "EVALUADA"]
    if malas:
        t += ["", "**Sin evaluar:** " + "; ".join("consulta %d (%s)" % (f["numero"], f["reason"]) for f in malas)]
    return "\n".join(t + ["", "**Regla, escrita antes de correr.** " + REGLA, "", "Hubo dos pruebas anteriores, que solo medían si los modelos copian el error: `RESULTADOS_ANTERIORES.md`.", ""])


# ---------------------------------------------------------------- ensayo sin internet
def transporte_simulado(modo="bueno"):
    """bueno: casos que muestran el error, bien calculados, y copiados del código si lo ve. flojo: casos que no lo muestran. equivocado: valores falsos."""
    from research_change_review._parts.independent_change_check.unchanged import inputs
    listas = {}
    for k, c in CALCULOS.items():
        f = {}
        for v in ("antes", "error"):
            e = {}
            exec(c[v], e)                              # código de calculos.py, no de un modelo
            f[v] = e["f"]
        listas[k] = {"bueno": [], "flojo": []}
        for x in inputs(recibe(c), "simulado"):
            try:
                a, b = f["antes"](**x), f["error"](**x)
            except (ValueError, ZeroDivisionError):
                continue
            listas[k]["flojo" if same(a, b, 0.01) else "bueno"].append((x, a, b))
        listas[k]["equivocado"] = listas[k]["bueno"]
    corto = lambda v: [round(z, 4) for z in v] if isinstance(v, list) else round(v, 4)

    def t(url, cabeceras, cuerpo, espera):
        d = json.loads(cuerpo.decode())
        c = d["messages"][-1]["content"]
        texto = c if isinstance(c, str) else c[0]["text"]
        k = next(x for x, y in CALCULOS.items() if y["breve"] in texto)
        ve = CALCULOS[k]["error"] in texto
        salida = json.dumps({"casos": [{"entrada": x, "esperado": 777 if modo == "equivocado" else corto(b if ve else a)} for x, a, b in listas[k][modo][:5]]})
        if "anthropic" in url:
            r = {"model": d["model"], "stop_reason": "end_turn", "content": [{"type": "text", "text": salida}], "usage": {"input_tokens": 300, "output_tokens": 200, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}
        else:
            r = {"model": d["model"], "choices": [{"finish_reason": "stop", "message": {"content": salida}}], "usage": {"prompt_tokens": 300, "completion_tokens": 200, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 300}}
        return 200, json.dumps(r).encode()
    return t


# ---------------------------------------------------------------- claves y corrida real
def problema_de_claves(c):
    """Dice qué pasa, sin mostrar nunca la clave."""
    a, d = c["anthropic"], c["deepseek"]
    if d.startswith("sk-ant-") and not a.startswith("sk-ant-"):
        return "parece que las claves están cambiadas de casilla"
    if not a.startswith("sk-ant-"):
        return "la de Anthropic debe empezar por sk-ant-"
    if not d.startswith("sk-") or d.startswith("sk-ant-"):
        return "la de DeepSeek debe empezar por sk- y no ser de Anthropic"
    if any(not x.isascii() or any(e.isspace() for e in x) for x in (a, d)):
        return "una clave trae espacios o caracteres extraños"
    return None


def pedir_claves():
    import tkinter as tk
    v = tk.Tk()
    v.title("Prueba con dos modelos")
    v.attributes("-topmost", True)
    tk.Label(v, justify="left", wraplength=430, text="Pegue las dos claves. Se usan solo en esta corrida: no se guardan ni se muestran.\n\nAl continuar se harán %d consultas. "
             "Tope de gasto: Anthropic %s USD y DeepSeek %s USD." % (len(plan()), TOPES["anthropic"], TOPES["deepseek"])).pack(padx=16, pady=10)
    campos, salida = {}, {}
    for p, n in NOMBRES.items():
        tk.Label(v, text="Clave de " + n).pack(anchor="w", padx=16)
        campos[p] = tk.Entry(v, show="*", width=58)
        campos[p].pack(padx=16, pady=(0, 8))

    def seguir():
        c = {p: e.get().strip() for p, e in campos.items()}
        if all(c.values()):
            salida.update(c)
            v.destroy()
    tk.Button(v, text="Autorizar el gasto y empezar", command=seguir).pack(side="left", padx=16, pady=12)
    tk.Button(v, text="Cancelar", command=v.destroy).pack(side="right", padx=16, pady=12)
    v.mainloop()
    return salida


def _guardar(carpeta, r, filas, integro, veredicto):
    for n, x in (("HOJA.md", hoja(r, filas, integro)), ("VEREDICTO.txt", veredicto + "\n")):
        with open(os.path.join(carpeta, n), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)


def real(pedir, transporte, resultados, decir=print, **mas):
    """0: completa. 1: incompleta. 2: no se corrió."""
    for p in glob.glob(os.path.join(resultados, "*_REAL", "VEREDICTO.txt")):
        with open(p, encoding="utf-8") as f:
            if f.read().startswith("COMPLETA"):
                decir("Ya hay una corrida real completa. No se repite: escoger entre varias falsearía el resultado.")
                return 2
    claves = pedir()
    if not claves or problema_de_claves(claves):
        decir("No se hizo ninguna consulta ni se gastó nada%s." % (": " + problema_de_claves(claves) if claves else ""))
        return 2

    def solo_oficiales(url, cabeceras, cuerpo, segundos):
        if url not in SITIOS.values():
            raise PermissionError("sitio no permitido")
        return transporte(url, cabeceras, cuerpo, segundos)
    carpeta = os.path.join(resultados, datetime.now().strftime("%Y-%m-%d_%H%M%S") + "_REAL")
    r, filas, integro = correr(claves, solo_oficiales, False, carpeta, decir, **mas)
    _guardar(carpeta, r, filas, integro, "SIN TERMINAR")
    filtradas = False
    for raiz, _, archivos in os.walk(carpeta):
        for a in archivos:
            with open(os.path.join(raiz, a), "rb") as f:
                b = f.read()
            filtradas |= any(k.encode() in b for k in claves.values())
    claves.clear()
    if filtradas:
        v, codigo = "NO USAR: una clave quedó escrita en un archivo. Anúlela ya en la página del proveedor.", 1
    elif r["completa"] and integro:
        v, codigo = "COMPLETA: se alcanzó el mínimo de respuestas fijado antes y el registro está íntegro. Lectura: %s. Se informa sea cual sea." % r["lectura"], 0
    else:
        v, codigo = "INCOMPLETA: no se lee como resultado. Esta carpeta se conserva y el intento se declara.", 1
    _guardar(carpeta, r, filas, integro, v)
    if not filtradas:
        decir("\n" + hoja(r, filas, integro))
    decir("\n" + v + "\nCarpeta: " + carpeta)
    return codigo


def abrir_modec(base):
    p = os.path.join(AQUI, "modec_ce.zip")
    with open(p, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != MODEC:
            raise ValueError("modec_ce.zip no es el original")
    with zipfile.ZipFile(p) as z:
        z.extractall(base)
    sys.path.insert(0, base)


def ensayo(base):
    for modo, espero in (("bueno", "CUMPLE EL MÍNIMO"), ("equivocado", "NO CUMPLE")):
        carpeta = os.path.join(base, "ensayo_" + modo)
        r, filas, integro = correr(dict.fromkeys(MODELOS, "simulada"), transporte_simulado(modo), True, carpeta, lambda *_: None, 0)
        if not (r["completa"] and integro and r["lectura"] == espero):
            raise RuntimeError("el ensayo sin internet no pasó")
    print("ENSAYO: PASA. Distingue un resultado bueno de uno malo. No midió a ningún modelo.")


def rehacer(carpeta):
    """Vuelve a revisar unas respuestas guardadas y compara con lo que dice el registro."""
    with open(os.path.join(carpeta, "registro.jsonl"), encoding="utf-8") as f:
        cadena = Chain.from_jsonl(f.read())
    e = cadena.entries
    filas = [x["data"] for x in e if x["kind"] == "consulta"]
    antes = {x["data"]["numero"]: x["data"] for x in e if x["kind"] == "revision"}
    for f in filas:
        if f["answer_sha256"]:
            with open(os.path.join(carpeta, "respuestas", "%02d.txt" % f["numero"]), "rb") as h:
                if hashlib.sha256(h.read()).hexdigest() != f["answer_sha256"]:
                    print("ATENCIÓN: la respuesta %d no es la que se recibió" % f["numero"])
                    return 1
    evaluar(filas, carpeta)
    iguales = cadena.problem() is None and all(all(f[k] == v for k, v in antes[f["numero"]].items()) for f in filas if f["estado"] == "EVALUADA")
    print("SE REPITE: el registro está íntegro y la revisión da lo mismo." if iguales else "ATENCIÓN: el registro está alterado o la revisión no da lo mismo.")
    return 0 if iguales else 1


def main(argv):
    if argv == ["--huella"]:
        print(huella())
        return 0
    if len(argv) == 2 and argv[0] == "--revisar":
        return rehacer(argv[1])
    base = tempfile.mkdtemp(prefix="dos_modelos_")
    try:
        print("PRUEBA CON DOS MODELOS\nHuella de la prueba: %s\n" % huella())
        print("Paso 1. Ensayo sin internet. Puede tardar unos minutos...")
        abrir_modec(base)
        ensayo(base)
        if argv == ["--ensayo"]:
            return 0
        if input("\nPaso 2. Prueba real, con gasto. Escriba APROBADA para seguir, o pulse Intro para salir: ").strip().upper() != "APROBADA":
            print("No se hizo ninguna consulta.")
            return 2
        from modec_ce.piloto import transporte_urllib
        return real(pedir_claves, transporte_urllib, os.path.join(AQUI, "RESULTADOS"))
    except Exception as e:
        print("\nNo se pudo terminar (%s). No se muestra más detalle para no exponer las claves." % type(e).__name__)
        return 2
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    codigo = main(sys.argv[1:])
    if sys.stdin and sys.stdin.isatty():
        try:
            input("\nIntro para cerrar. ")
        except EOFError:
            pass
    raise SystemExit(codigo)
