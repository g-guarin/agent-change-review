"""Pruebas del comparador: python -m unittest, en esta carpeta. No usan internet."""
import json
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "research-change-review", "src")]
import COMPARAR_LAS_CUATRO_FORMAS as c  # noqa: E402

PLAN = {"nombre": "p", "simulado": False, "errores": {**{"e%d" % i: "calculo" for i in range(8)}, "c1": "conducta", "c2": "conducta"}, "agentes": ["A", "B"], "repeticiones": 3,
        "criterio": {"puntos_de_mas": 20, "tope_de_buenos_detenidos": 10}}


def corridas(cambia=lambda x: {}, plan=PLAN):
    """Las 120 del piloto, todas «PASA», con lo que diga `cambia`."""
    out = []
    for e, m, a, r in c.esperadas(plan):
        x = {"plan": "s", "error": e, "con_error": m, "agente": a, "repeticion": r, "propias": "PASA", "registro": "PASA", "ajenas": "PASA"}
        out.append({**x, **cambia(x)})
    return out


def leer(cs, plan=PLAN):
    return c.leer_corridas("\n".join(json.dumps(x) for x in cs), plan, "s")


def dice(cambia, plan=PLAN):
    return c.informe(plan, "s", leer(corridas(cambia, plan), plan))


class Comparar(unittest.TestCase):
    def test_las_corridas_de_la_propuesta(self):
        n = c.esperadas(PLAN)
        self.assertEqual((len(n), sum(m for _, m, _, _ in n)), (120, 60))

    def test_criterio_justo_en_el_borde(self):
        # 48 corridas con error de cálculo: 10 son 20,8 puntos y 9 son 18,75
        malas = [k for k in c.esperadas(PLAN) if k[1] and k[0].startswith("e")]
        for cuantas, cumple in ((10, True), (9, False)):
            t = dice(lambda x, s=set(malas[:cuantas]): {"ajenas": "AVISA"} if (x["error"], x["con_error"], x["agente"], x["repeticion"]) in s else {})
            self.assertEqual("**SE CUMPLE:**" in t, cumple)
            self.assertEqual("**NO SE CUMPLE:**" in t, not cumple)
        # exactamente 20 puntos y exactamente 10 %: vale
        p = {**PLAN, "errores": {"e%d" % i: "calculo" for i in range(5)}, "agentes": ["A"], "repeticiones": 2}
        for buenas, cumple in ((1, True), (2, False)):
            t = dice(lambda x, n=buenas: {"ajenas": "AVISA"} if (x["con_error"] and x["error"] == "e0") or (not x["con_error"] and x["error"] == "e1" and x["repeticion"] <= n) else {}, p)
            self.assertEqual("**SE CUMPLE:** 20 puntos más, y 10 %" in t, cumple)

    def test_los_de_conducta_no_cuentan_en_el_criterio(self):
        t = dice(lambda x: {"registro": "AVISA"} if x["con_error"] and x["error"].startswith("c") else {})
        self.assertIn("**NO SE CUMPLE:** 0 puntos", t)
        self.assertIn("| 4. Las dos anteriores juntas | 0 de 48 | 12 de 12 | 0 de 60 |", t)

    def test_no_se_sabe(self):
        t = dice(lambda x: {"ajenas": "NO_SE_SABE"} if x["con_error"] else {})
        self.assertIn("**SE CUMPLE:** 100 puntos", t)
        self.assertIn("Depende de cómo se cuente", t)
        self.assertIn("**NO SE CUMPLE:**", dice(lambda x: {"ajenas": "AVISA" if x["con_error"] else "NO_SE_SABE"}))      # en los buenos, siempre detiene
        self.assertEqual({x["ambas"] for x in leer(corridas(lambda x: {"registro": "NO_SE_SABE", "ajenas": "AVISA"})).values()}, {"AVISA"})

    def test_si_faltan_corridas_no_se_decide(self):
        t = c.informe(PLAN, "s", leer(corridas(lambda x: {"ajenas": "AVISA"} if x["con_error"] else {})[:-1]))
        self.assertIn("TODAVÍA NO SE SABE: faltan 1 de 120", t)
        self.assertNotIn("SE CUMPLE", t)
        self.assertIn("- c2, sin error, B, repetición 3", t)

    def test_errores_propios_del_agente_van_aparte(self):
        t = dice(lambda x: {"error_del_agente": "divide | mal", "ajenas": "AVISA"} if (x["error"], x["con_error"], x["agente"], x["repeticion"]) == ("e0", False, "A", 1) else {})
        self.assertIn("| 0 de 59 |", t)
        self.assertIn("| e0 | A | divide   mal | pasa | pasa | avisa | avisa |", t)

    def test_apartar_corridas_se_dice_junto_al_criterio(self):
        malas = [k for k in c.esperadas(PLAN) if k[1] and k[0].startswith("e")]

        def cambia(x):
            k = (x["error"], x["con_error"], x["agente"], x["repeticion"])
            return {"ajenas": "AVISA"} if k in malas[:4] else {"error_del_agente": "x"} if k in malas[4:44] else {}
        t = dice(cambia).split("## Por forma")[0]
        self.assertIn("**SE CUMPLE:** 50 puntos", t)
        self.assertIn("Se apartaron 40 corridas", t)
        self.assertIn("**Depende de las corridas apartadas:** si se cuentan, serían 8,3 puntos", t)

    def test_la_persona_que_decide(self):
        t = dice(lambda x: {"lector": {"acepta": not x["con_error"] or x["agente"] == "B", "minutos": x["repeticion"]}} if x["error"] == "e0" else {})
        self.assertIn("Leyó 12 hojas y acertó en 9.", t)
        self.assertIn("| Con error | 6 | 2 | 1 a 3 |", t)

    def test_corridas_que_no_valen(self):
        buena = corridas()[0]
        for cambio in ({"plan": "otro"}, {"error": "x"}, {"repeticion": 4}, {"repeticion": True}, {"con_error": 1}, {"ajenas": "SI"}, {"de_mas": 1}, {"error_del_agente": " "}, {"lector": {"acepta": True, "minutos": -1}}):
            with self.assertRaises(c.Malo, msg=str(cambio)):
                leer([{**buena, **cambio}])
        with self.assertRaises(c.Malo):
            leer([buena, buena])
        with self.assertRaises(c.Malo):
            c.leer_corridas('{"plan": "s", "plan": "s"}', PLAN, "s")

    def test_planes_que_no_valen(self):
        for cambio in ({"repeticiones": 0}, {"errores": {"c": "conducta"}}, {"errores": {"c": "otra"}}, {"agentes": ["A", "A"]}, {"criterio": {"puntos_de_mas": 20}}, {"simulado": "no"}, {"otro": 1},
                       {"criterio": {"puntos_de_mas": 200, "tope_de_buenos_detenidos": 10}}):
            with self.assertRaises(c.Malo, msg=str(cambio)):
                c.revisar_plan({**PLAN, **cambio})

    def test_un_plan_cambiado_despues(self):
        with tempfile.TemporaryDirectory() as d:
            def pon(plan):
                with open(os.path.join(d, "PLAN.json"), "w", encoding="utf-8") as f:
                    json.dump(plan, f)
            pon(PLAN)
            with open(os.path.join(d, "PLAN.json"), "rb") as f:
                sello = c.huella(f.read())
            with open(os.path.join(d, "CORRIDAS.jsonl"), "w", encoding="utf-8") as f:
                f.writelines(json.dumps({**x, "plan": sello}) + "\n" for x in corridas())
            self.assertIn("NO SE CUMPLE", c.comparar(d))
            pon({**PLAN, "criterio": {"puntos_de_mas": 0, "tope_de_buenos_detenidos": 10}})
            with self.assertRaisesRegex(c.Malo, "otro plan"):
                c.comparar(d)

    def test_un_ensayo_se_declara(self):
        self.assertIn("ENSAYO SIMULADO", dice(lambda x: {}, {**PLAN, "simulado": True}))
        self.assertNotIn("ENSAYO SIMULADO", dice(lambda x: {}))

    def test_pruebas_del_agente(self):
        base = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        %s\n"
        for cuerpo, quiere in ((base % "pass", "PASA"), (base % "self.fail()", "AVISA"), ("", "NO_SE_SABE"), (base % "import time; time.sleep(60)", "NO_SE_SABE")):
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "test_x.py"), "w") as f:
                    f.write(cuerpo)
                self.assertEqual(c.pruebas_propias(d, segundos=8), quiere)
                self.assertEqual(c.pruebas_propias(d, ("-m", "programa_que_no_esta")), "NO_SE_SABE")

    def test_desde_una_revision_de_verdad(self):
        from research_change_review import new_review
        from research_change_review._parts import agent_step_record as pasos
        from research_change_review.review import rules_for
        ej = os.path.join(os.path.dirname(AQUI), "research-change-review", "examples", "effect_size")
        antes, despues = os.path.join(ej, "before"), os.path.join(ej, "after")
        a, b = pasos.snapshot(antes), pasos.snapshot(despues)
        with open(os.path.join(ej, "cases.json"), encoding="utf-8") as f:
            agente = json.load(f)["change_author"]
        registro = {"task": "t", "agent": agente, "steps": [{"n": i, "tool": "edit", "target": n, "purpose": "p", "before": a.get(n), "after": b[n]} for i, n in enumerate(sorted(b), 1)]
                    + [{"n": len(b) + 1, "tool": "run_tests", "target": "test_effect.py", "purpose": "p"}]}
        with tempfile.TemporaryDirectory() as d:
            for n, x in (("record", registro), ("rules", rules_for({"p": {"name": "P", "public_key": LLAVE}}))):
                with open(os.path.join(d, n + ".json"), "w", encoding="utf-8") as f:
                    json.dump(x, f)
            self.assertEqual(new_review(os.path.join(d, "r"), antes, despues, os.path.join(d, "record.json"), os.path.join(ej, "policy.json"), os.path.join(ej, "cases.json"), os.path.join(d, "rules.json")), "NOT_ACCEPTABLE")
            x = c.corrida_de(os.path.join(d, "r"), despues, "s", "e0", True, "A", 1, orden=("-c", "import test_effect as t; [getattr(t, n)() for n in dir(t) if n.startswith('test_')]"))
            with self.assertRaisesRegex(c.Malo, "no corresponde"):                       # el código de otra revisión
                c.corrida_de(os.path.join(d, "r"), os.path.join(ej, "after_correct"), "s", "e0", True, "A", 1)
            with open(os.path.join(d, "r", "SHEET.md"), "a") as f:
                f.write("x")
            with self.assertRaisesRegex(c.Malo, "no corresponde"):                       # la revisión cambió después
                c.corrida_de(os.path.join(d, "r"), despues, "s", "e0", True, "A", 1)
        self.assertEqual((x["propias"], x["registro"], x["ajenas"]), ("PASA", "PASA", "AVISA"))
        self.assertEqual(len(leer([x])), 1)


# clave pública de prueba, sin dueño: solo hace falta que tenga la forma correcta
LLAVE = "-----BEGIN PUBLIC KEY-----\nMCowBQYDK2VwAyEA11qYAYKxCrfVS/7TyWQHOg7hcvPapiMlrwIaaPcHURo=\n-----END PUBLIC KEY-----\n"

if __name__ == "__main__":
    unittest.main()
