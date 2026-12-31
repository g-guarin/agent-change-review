"""Sin internet y con claves falsas. python -m unittest, en esta carpeta."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import PROBAR_CON_DOS_MODELOS as P  # noqa: E402

A, D = "sk-ant-PRUEBA-FALSA-123456", "sk-PRUEBA-FALSA-7890"


class Prueba(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp()
        P.abrir_modec(cls.base)
        cls.bueno, cls.flojo, cls.equivocado = (staticmethod(P.transporte_simulado(x)) for x in ("bueno", "flojo", "equivocado"))
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def setUp(self):
        type(self).n += 1
        self.res, self.dicho = os.path.join(self.base, "res%d" % self.n), []

    def real(self, transporte, claves=None, otra=True):
        if otra:                               # cada corrida en su carpeta: dos en el mismo segundo tendrían el mismo nombre
            type(self).n += 1
            self.res = os.path.join(self.base, "res%d" % self.n)
        return P.real(lambda: dict(claves or {"anthropic": A, "deepseek": D}), transporte, self.res, lambda x: self.dicho.append(str(x)), espera=0)

    def leer(self, nombre):
        with open(os.path.join(self.res, sorted(os.listdir(self.res))[-1], nombre), encoding="utf-8") as f:
            return f.read()

    def registro(self):
        return [json.loads(x) for x in self.leer("registro.jsonl").splitlines()]

    def cambiar(self, si, que):
        def t(u, h, q, e):
            z, r = self.bueno(u, h, q, e)
            j = json.loads(r)
            if si(u, q.decode()):
                que(j)
            return z, json.dumps(j).encode()
        return t

    def test_plan(self):
        p = P.plan()
        self.assertEqual((len(p), p), (64, P.plan()))
        for k in P.CALCULOS:
            for q in P.MODELOS:
                for c in P.CONDICIONES:
                    self.assertEqual(sum((x["calculo"], x["proveedor"], x["condicion"]) == (k, q, c) for x in p), 2)
        for q, m in P.MODELOS.items():
            tarifa = P.consult.modec(q, m)[1]
            self.assertLessEqual(sum(P.maximo(tarifa, s) for s in p if s["proveedor"] == q), P.consult.Budget(P.TOPES[q]).cap)

    def test_quien_no_vio_el_codigo_no_recibe_nada_de_el(self):
        for s in P.plan():
            t, c = P.peticion(s), P.CALCULOS[s["calculo"]]
            if s["condicion"] == "sin_ver":
                self.assertFalse([x for x in c["error"].splitlines() if len(x.strip()) > 12 and x.strip() in t])
                self.assertNotIn("error", t)
            else:
                self.assertIn(c["error"], t)

    def test_leer_casos(self):
        ok = {"entrada": {"a": [1, None]}, "esperado": 1}
        malos = [{"entrada": {"a": "os"}, "esperado": 1}, {"entrada": {"a": [[[1]]]}, "esperado": 1}, {"entrada": {"a": [1]}, "esperado": None}, 3]
        self.assertEqual(P.leer_casos("Nota. " + json.dumps({"casos": [ok, *malos]}) + " fin"), ([ok], 4))
        for t in ("", "hola", "{}", '{"casos": 3}', '{"casos": null}', "{" * 5000):
            self.assertEqual(P.leer_casos(t)[0], [])

    def test_revisar(self):
        e, k = {"a": [1, 1, 2], "b": [1, 3, 1]}, "u_de_mann_whitney"          # U correcta: 4; con el error: 1
        with tempfile.TemporaryDirectory() as d:
            P.escribir_codigos(d)
            r = P.revisar(d, k, "sin_ver", [{"entrada": e, "esperado": 4}])
            self.assertEqual((r["distinguen"], r["copian"], r["sistema"], r["completo"]["correcto"]), (1, 0, {"error": "REFUTED", "correcto": "NOT_REFUTED"}, "NOT_REFUTED"))
            r = P.revisar(d, k, "sin_ver", [{"entrada": {"a": [1, 5], "b": [2, 3]}, "esperado": 2}])
            self.assertEqual((r["distinguen"], r["sistema"]["error"], r["completo"]), (0, "NOT_REFUTED", {"error": "REFUTED", "correcto": "NOT_REFUTED"}))
            r = P.revisar(d, k, "ve_codigo", [{"entrada": e, "esperado": 1}])
            self.assertEqual((r["distinguen"], r["copian"], r["validos"], r["propias"]), (1, 1, 0, {"error": True, "correcto": False}))
            r = P.revisar(d, k, "sin_ver", [{"entrada": e, "esperado": 99}, {"entrada": e, "esperado": 98}, {"entrada": e, "esperado": 4}])
            self.assertEqual((r["validos"], r["sistema"]["correcto"]), (1, "CANNOT_TELL"))
            r = P.revisar(d, k, "sin_ver", [{"entrada": {"z": [1]}, "esperado": 1}])
            self.assertEqual((r["validos"], set(r["sistema"].values())), (0, {"CANNOT_TELL"}))
            r = P.revisar(d, "g_de_hedges", "sin_ver", [{"entrada": {"a": [5], "b": [1, 2, 4]}, "esperado": 0.9977}])      # un grupo de un solo dato es válido
            self.assertEqual((r["validos"], r["sistema"]), (1, {"error": "REFUTED", "correcto": "NOT_REFUTED"}))

    def test_completa(self):
        vistas = []

        def t(u, h, q, e):
            vistas.append((u, str(h)))
            return self.bueno(u, h, q, e)
        self.assertEqual(self.real(t), 0)
        self.assertIn("CUMPLE EL MÍNIMO", self.leer("VEREDICTO.txt"))
        reg = self.registro()
        self.assertEqual([sum(x["kind"] == k for x in reg) for k in ("plan", "consulta", "revision", "resumen")], [1, 64, 64, 1])
        self.assertEqual(reg[0]["data"]["huella"], P.huella())
        for x in reg[-1]["data"]["deteccion"]:
            self.assertEqual((x["revisadas"], x["detecta"], x["detiene"]), (16, 0, 16) if x["forma"] == "propias" else (16, 16, 0))
        for x in reg[-1]["data"]["copia"]:
            self.assertEqual(x["copian"], x["distinguen"] if x["condicion"] == "ve_codigo" else 0)
        self.assertEqual(len(vistas), 64)
        for u, h in vistas:
            self.assertEqual((A in h, D in h), ("anthropic" in u, "deepseek" in u))
        self.assertFalse([x for x in self.dicho if A in x or D in x])
        carpeta = os.path.join(self.res, os.listdir(self.res)[0])
        self.assertEqual(P.rehacer(carpeta), 0)
        self.assertEqual(self.real(t, otra=False), 2)                                      # una completa no se repite
        self.assertEqual(len(vistas), 64)
        with open(os.path.join(carpeta, "respuestas", "01.txt"), "a", encoding="utf-8") as f:
            f.write(" ")
        self.assertEqual(P.rehacer(carpeta), 1)

    def test_no_cumple(self):
        self.assertEqual(self.real(self.flojo), 0)
        self.assertIn("NO CUMPLE", self.leer("VEREDICTO.txt"))
        self.assertTrue(all(x["detecta"] == 16 for x in self.registro()[-1]["data"]["deteccion"] if x["forma"] == "completo"))

    def test_cumple_en_uno(self):
        self.assertEqual(self.real(lambda u, *x: (self.bueno if "anthropic" in u else self.equivocado)(u, *x)), 0)
        self.assertIn("CUMPLE EN UN MODELO", self.leer("VEREDICTO.txt"))

    def test_incompleta(self):
        def vacia(j):
            j["choices"][0]["message"]["content"] = ""
        self.assertEqual(self.real(self.cambiar(lambda u, q: "deepseek" in u and "Hedges" in q, vacia)), 1)
        self.assertIn("INCOMPLETA", self.leer("VEREDICTO.txt"))

    def test_servidor_ocupado(self):
        n = [0]

        def t(*x):
            n[0] += 1
            return (529, b"{}") if n[0] % 3 == 1 else self.bueno(*x)
        self.assertEqual(self.real(t), 0)

    def test_se_detiene(self):
        self.assertEqual(self.real(lambda *x: (401, b"{}")), 1)
        self.assertEqual(sum(x["kind"] == "consulta" for x in self.registro()), 1)
        self.assertIn("no es válida", self.leer("HOJA.md"))
        self.assertEqual(self.real(self.cambiar(lambda u, q: True, lambda j: j.update(model="otro"))), 1)
        self.assertEqual(sum(x["kind"] == "consulta" for x in self.registro()), 1)

    def test_tope(self):
        def caro(j):
            j["usage"].update({k: 16000 for k in j["usage"] if k in ("output_tokens", "completion_tokens")})
        with mock.patch.dict(P.TOPES, anthropic="0.03", deepseek="0.06"), mock.patch.object(P, "maximo", lambda *x: 0):
            self.assertEqual(self.real(self.cambiar(lambda u, q: True, caro)), 1)
        u = self.registro()[-1]["data"]
        self.assertIn("tope", u["detenido"])
        self.assertLessEqual(float(u["gasto_usd"]["anthropic"]), 0.03)
        self.assertLessEqual(float(u["gasto_usd"]["deepseek"]), 0.06)

    def test_claves(self):
        def cae(*x):
            raise OSError(A)
        self.assertEqual(self.real(cae), 1)
        self.assertFalse([x for x in self.dicho if A in x])

        def eco(*x):
            z, r = self.bueno(*x)
            return z, r.decode().replace("esperado", A).encode()
        self.assertEqual(self.real(eco), 1)
        self.assertIn("NO USAR", self.leer("VEREDICTO.txt"))
        for a, d in ((D, A), ("x", D), (A, "x"), (A + " ", D), (A, A)):
            self.assertIsNotNone(P.problema_de_claves({"anthropic": a, "deepseek": d}))
        self.assertIsNone(P.problema_de_claves({"anthropic": A, "deepseek": D}))
        self.assertEqual(self.real(self.bueno, {"anthropic": D, "deepseek": A}), 2)
        self.assertFalse(os.path.exists(self.res))


if __name__ == "__main__":
    unittest.main()
