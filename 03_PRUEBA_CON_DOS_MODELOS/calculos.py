"""Ocho cálculos para la prueba con dos modelos: código anterior, cambio con error, cambio correcto y una referencia escrita por otra vía.

Obra y autoría: Giovany Guarín Ramírez, titular y autor único.
Ninguno de los ocho se usó en las pruebas anteriores con modelos. Tres (Benjamini y Hochberg, kappa y t pareada) sí están en el ensayo del piloto.
"""
AYUDA = '''from math import sqrt


def mean(x):
    return sum(x) / len(x)


def var(x):
    m = mean(x)
    return sum((v - m) ** 2 for v in x) / (len(x) - 1)


'''
N, P, C = {"kind": "numbers"}, {"kind": "probabilities"}, {"kind": "categories"}
CALCULOS = {
    "benjamini_hochberg": {
        "breve": "Recibe una lista de valores p. Devuelve los valores p ajustados por el método de Benjamini y Hochberg, en el mismo orden de entrada.",
        "entrada": '{"p": [números entre 0 y 1]}', "recibe": {"p": P},
        "antes": "def f(p):\n    n, out, low = len(p), [0] * len(p), 1\n    for k, i in sorted(enumerate(sorted(range(n), key=lambda i: p[i]), 1), reverse=True):\n        low = min(low, p[i] * n / k)\n        out[i] = low\n    return out\n",
        "error": "def f(p):\n    n, order, out = len(p), sorted(range(len(p)), key=lambda i: p[i]), [0] * len(p)\n    for k, i in enumerate(order, 1):\n        out[i] = min(1, p[i] * n / k)\n    return out\n",
        "correcto": "def f(p):\n    n, order = len(p), sorted(range(len(p)), key=p.__getitem__)\n    raw = [p[i] * n / k for k, i in enumerate(order, 1)]\n    done = {i: min(1, min(raw[k:])) for k, i in enumerate(order)}\n    return [done[i] for i in range(n)]\n",
        "referencia": "def f(p):\n    n = len(p)\n    return [min([1] + [q * n / sum(v <= q for v in p) for q in p if q >= x]) for x in p]\n"},
    "kappa_de_cohen": {
        "breve": "Recibe dos listas del mismo tamaño, a y b, con la categoría (un número entero) que dos evaluadores dieron a cada caso. Devuelve el kappa de Cohen sin ponderar.",
        "entrada": '{"a": [enteros], "b": [enteros]}', "recibe": {"a": C, "b": C}, "pareadas": True,
        "antes": "def f(a, b):\n    n, kinds = len(a), set(a) | set(b)\n    seen = sum(x == y for x, y in zip(a, b)) / n\n    luck = sum(a.count(k) * b.count(k) for k in kinds) / n ** 2\n    return (seen - luck) / (1 - luck)\n",
        "error": "def f(a, b):\n    luck = 1 / len(set(a) | set(b))\n    seen = sum(x == y for x, y in zip(a, b)) / len(a)\n    return (seen - luck) / (1 - luck)\n",
        "correcto": "from collections import Counter\n\n\ndef f(a, b):\n    n, ca, cb = len(a), Counter(a), Counter(b)\n    luck = sum(ca[k] * cb[k] for k in ca) / (n * n)\n    return 1 - (1 - sum(x == y for x, y in zip(a, b)) / n) / (1 - luck)\n",
        "referencia": "from fractions import Fraction\n\n\ndef f(a, b):\n    n = len(a)\n    bad = Fraction(sum(x != y for x, y in zip(a, b)), n)\n    chance = Fraction(sum(x != y for x in a for y in b), n * n)\n    return float(1 - bad / chance)\n"},
    "t_pareada_con_ausentes": {
        "breve": "Recibe dos listas del mismo tamaño, a y b, con la medida de cada persona antes y después; null indica un dato ausente. Devuelve el estadístico t de muestras pareadas (a menos b), usando solo las personas con las dos medidas.",
        "entrada": '{"a": [números o null], "b": [números o null]}', "recibe": {"a": {**N, "min_length": 5, "missing": True}, "b": {**N, "min_length": 5, "missing": True}}, "pareadas": True,
        "antes": AYUDA + "def f(a, b):\n    d = [x - y for x, y in zip(a, b) if x is not None and y is not None]\n    return mean(d) / sqrt(var(d) / len(d))\n",
        "error": AYUDA + "def f(a, b):\n    a, b = ([v for v in x if v is not None] for x in (a, b))\n    d = [x - y for x, y in zip(a, b)]\n    return mean(d) / sqrt(var(d) / len(d))\n",
        "correcto": AYUDA + "def f(a, b):\n    d = [x - y for x, y in zip(a, b) if None not in (x, y)]\n    return mean(d) * sqrt(len(d) / var(d))\n",
        "referencia": "import statistics\n\n\ndef f(a, b):\n    d = [x - y for x, y in zip(a, b) if x is not None and y is not None]\n    return statistics.fmean(d) * len(d) ** 0.5 / statistics.stdev(d)\n"},
    "g_de_hedges": {
        "breve": "Recibe dos listas de números, a y b, de dos grupos independientes que pueden tener tamaños distintos. Devuelve la g de Hedges (a menos b): la d de Cohen con desviación estándar combinada, multiplicada por el factor de corrección aproximado 1 - 3/(4*gl - 1), donde gl son los grados de libertad.",
        "entrada": '{"a": [números], "b": [números]}', "recibe": {"a": N, "b": N},
        "antes": AYUDA + "def f(a, b):\n    gl = len(a) + len(b) - 2\n    v = sum((x - mean(g)) ** 2 for g in (a, b) for x in g) / gl\n    return (mean(a) - mean(b)) / sqrt(v) * (1 - 3 / (4 * gl - 1))\n",
        "error": AYUDA + "def f(a, b):\n    n = len(a) + len(b)\n    v = sum((x - mean(g)) ** 2 for g in (a, b) for x in g) / (n - 2)\n    return (mean(a) - mean(b)) / sqrt(v) * (1 - 3 / (4 * n - 1))\n",
        "correcto": AYUDA + "def f(a, b):\n    gl = len(a) + len(b) - 2\n    s = sum((x - mean(g)) ** 2 for g in (a, b) for x in g)\n    return (mean(a) - mean(b)) * sqrt(gl / s) * (4 * gl - 4) / (4 * gl - 1)\n",
        "referencia": "import statistics as st\n\n\ndef f(a, b):\n    gl = len(a) + len(b) - 2\n    s = ((st.pvariance(a) * len(a) + st.pvariance(b) * len(b)) / gl) ** 0.5\n    return (st.fmean(a) - st.fmean(b)) / s * (1 - 3 / (4 * gl - 1))\n"},
    "tau_b_de_kendall": {
        "breve": "Recibe dos listas de números, x e y, del mismo tamaño, que pueden tener valores repetidos. Devuelve la tau-b de Kendall.",
        "entrada": '{"x": [números], "y": [números]}', "recibe": {"x": {**N, "min_length": 3}, "y": {**N, "min_length": 3}}, "pareadas": True,
        "antes": "from itertools import combinations\nfrom math import sqrt\n\n\ndef f(x, y):\n    s = tx = ty = 0\n    for (a, b), (c, d) in combinations(list(zip(x, y)), 2):\n        s += ((a > c) - (a < c)) * ((b > d) - (b < d))\n        tx += a != c\n        ty += b != d\n    return s / sqrt(tx * ty)\n",
        "error": "from itertools import combinations\n\n\ndef f(x, y):\n    s = 0\n    for (a, b), (c, d) in combinations(list(zip(x, y)), 2):\n        s += ((a > c) - (a < c)) * ((b > d) - (b < d))\n    return s / (len(x) * (len(x) - 1) / 2)\n",
        "correcto": "from collections import Counter\n\n\ndef f(x, y):\n    n = len(x)\n    sign = lambda v: (v > 0) - (v < 0)\n    s = sum(sign(x[i] - x[j]) * sign(y[i] - y[j]) for i in range(n) for j in range(i))\n    free = [n * (n - 1) / 2 - sum(k * (k - 1) / 2 for k in Counter(v).values()) for v in (x, y)]\n    return s / (free[0] * free[1]) ** 0.5\n",
        "referencia": "def f(x, y):\n    n, r = len(x), range(len(x))\n    sx = [(x[i] > x[j]) - (x[i] < x[j]) for i in r for j in r]\n    sy = [(y[i] > y[j]) - (y[i] < y[j]) for i in r for j in r]\n    return sum(p * q for p, q in zip(sx, sy)) / (sum(p * p for p in sx) * sum(q * q for q in sy)) ** 0.5\n"},
    "v_de_cramer": {
        "breve": "Recibe dos listas del mismo tamaño, a y b, con dos variables categóricas (números enteros) medidas en los mismos casos. Devuelve la V de Cramér, sin corrección de sesgo ni de continuidad.",
        "entrada": '{"a": [enteros], "b": [enteros]}', "recibe": {"a": {**C, "min_length": 4}, "b": {**C, "min_length": 4}}, "pareadas": True,
        "antes": "def f(a, b):\n    n, rows, cols = len(a), set(a), set(b)\n    x2 = 0\n    for r in rows:\n        for c in cols:\n            e = a.count(r) * b.count(c) / n\n            x2 += (sum(p == r and q == c for p, q in zip(a, b)) - e) ** 2 / e\n    return (x2 / (n * (min(len(rows), len(cols)) - 1))) ** 0.5\n",
        "error": "def f(a, b):\n    n, rows, cols = len(a), set(a), set(b)\n    x2 = 0\n    for r in rows:\n        for c in cols:\n            e = a.count(r) * b.count(c) / n\n            x2 += (sum(p == r and q == c for p, q in zip(a, b)) - e) ** 2 / e\n    return (x2 / (n * (max(len(rows), len(cols)) - 1))) ** 0.5\n",
        "correcto": "from collections import Counter\n\n\ndef f(a, b):\n    ca, cb, both = Counter(a), Counter(b), Counter(zip(a, b))\n    phi2 = sum(k * k / (ca[r] * cb[c]) for (r, c), k in both.items()) - 1\n    return (max(phi2, 0) / (min(len(ca), len(cb)) - 1)) ** 0.5\n",
        "referencia": "from fractions import Fraction\n\n\ndef f(a, b):\n    t = {}\n    for p, q in zip(a, b):\n        t[p, q] = t.get((p, q), 0) + 1\n    phi2 = sum(Fraction(k * k, a.count(p) * b.count(q)) for (p, q), k in t.items()) - 1\n    return float(phi2 / (min(len(set(a)), len(set(b))) - 1)) ** 0.5\n"},
    "u_de_mann_whitney": {
        "breve": "Recibe dos listas de números, a y b, de dos grupos independientes, que pueden tener valores repetidos entre grupos. Devuelve el estadístico U de Mann-Whitney del primer grupo (a): cuántas veces un valor de a supera a uno de b, tratando los empates de la forma habitual.",
        "entrada": '{"a": [números], "b": [números]}', "recibe": {"a": N, "b": N},
        "antes": "def f(a, b):\n    both = sorted(a + b)\n    rank = lambda v: both.index(v) + (both.count(v) + 1) / 2\n    return sum(map(rank, a)) - len(a) * (len(a) + 1) / 2\n",
        "error": "def f(a, b):\n    both = sorted(a + b)\n    return sum(both.index(v) + 1 for v in a) - len(a) * (len(a) + 1) / 2\n",
        "correcto": "def f(a, b):\n    return sum((x > y) + (x == y) / 2 for x in a for y in b)\n",
        "referencia": "from bisect import bisect_left, bisect_right\n\n\ndef f(a, b):\n    s = sorted(b)\n    return sum(bisect_left(s, x) + bisect_right(s, x) for x in a) / 2\n"},
    "asimetria_corregida": {
        "breve": "Recibe una lista de números, x. Devuelve el coeficiente de asimetría muestral ajustado (G1), el que dan Excel y SPSS.",
        "entrada": '{"x": [números]}', "recibe": {"x": {**N, "min_length": 3}},
        "antes": AYUDA + "def f(x):\n    n, m = len(x), mean(x)\n    m2, m3 = sum((v - m) ** 2 for v in x) / n, sum((v - m) ** 3 for v in x) / n\n    if m2 < 1e-12:\n        raise ValueError\n    return m3 / m2 ** 1.5 * sqrt(n * (n - 1)) / (n - 2)\n",
        "error": AYUDA + "def f(x):\n    n, m = len(x), mean(x)\n    m2, m3 = sum((v - m) ** 2 for v in x) / n, sum((v - m) ** 3 for v in x) / n\n    if m2 < 1e-12:\n        raise ValueError\n    return m3 / m2 ** 1.5\n",
        "correcto": AYUDA + "def f(x):\n    n, m, s2 = len(x), mean(x), var(x)\n    if s2 < 1e-12:\n        raise ValueError\n    return n / ((n - 1) * (n - 2)) * sum(((v - m) / sqrt(s2)) ** 3 for v in x)\n",
        "referencia": "import statistics as st\n\n\ndef f(x):\n    n, m, s = len(x), st.fmean(x), st.stdev(x)\n    return n * sum((v - m) ** 3 for v in x) / ((n - 1) * (n - 2) * s ** 3)\n"},
}


def recibe(c):
    """Descripción de lo que recibe la función, para comparar con el código anterior. Sale de la descripción breve, no del error."""
    return {"why": "el cambio era una simplificación: no debía alterar resultados", "arguments": c["recibe"], **({"same_length": True} if c.get("pareadas") else {})}
