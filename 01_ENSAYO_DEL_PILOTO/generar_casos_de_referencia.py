"""Calcula los resultados esperados por una vía distinta de la del código que se prueba. Necesita scipy y statsmodels; solo se corre para rehacer el archivo."""
import json
import os

import numpy as np
import scipy
import statsmodels
from scipy import stats
from statsmodels.stats.inter_rater import cohens_kappa, to_table
from statsmodels.stats.multitest import multipletests

G = [{"a": [1, 2, 3], "b": [4, 6, 8]}, {"a": [1, 2, 3], "b": [2, 4, 9, 12, 5]}, {"a": [5, 7], "b": [1, 2, 3, 9]}, {"a": [10, 12, 9, 15, 11, 14], "b": [8, 20, 3]}]
P = [{"p": [0.01, 0.2, 0.03]}, {"p": [0.01, 0.04, 0.03, 0.005]}, {"p": [0.02, 0.021, 0.022, 0.6]}, {"p": [0.3, 0.5, 0.9]}]


def cronbach(rows):                      # por análisis de varianza de dos vías: 1 - CM residual / CM personas
    x = np.array(rows, float)
    n, k = x.shape
    m = x.mean()
    sp, si = k * ((x.mean(1) - m) ** 2).sum(), n * ((x.mean(0) - m) ** 2).sum()
    return 1 - (((x - m) ** 2).sum() - sp - si) / ((n - 1) * (k - 1)) / (sp / (n - 1))


def nan(v):
    return np.array([np.nan if y is None else y for y in v], float)


VIAS = {
    "d de Cohen": ("t de Student de scipy.stats.ttest_ind por raíz(1/na + 1/nb)", G, lambda a, b: stats.ttest_ind(a, b).statistic * (1 / len(a) + 1 / len(b)) ** 0.5),
    "t de Welch": ("scipy.stats.ttest_ind con equal_var=False", G, lambda a, b: stats.ttest_ind(a, b, equal_var=False).statistic),
    "alfa de Cronbach": ("análisis de varianza de dos vías, con numpy", [{"rows": [[1, 2], [2, 1], [3, 3]]}, {"rows": [[1, 2, 2], [3, 3, 9], [4, 5, 5], [2, 2, 1]]}, {"rows": [[1, 10], [2, 30], [3, 20], [5, 50]]}], cronbach),
    "ajuste de Holm": ("statsmodels multipletests, method=holm", P, lambda p: multipletests(p, method="holm")[1]),
    "ajuste de Benjamini y Hochberg": ("statsmodels multipletests, method=fdr_bh", P, lambda p: multipletests(p, method="fdr_bh")[1]),
    "correlación de Spearman": ("scipy.stats.spearmanr", [{"x": [1, 2, 3, 4], "y": [2, 1, 4, 3]}, {"x": [1, 2, 2, 4, 5], "y": [3, 1, 5, 4, 4]}, {"x": [3, 3, 3, 1], "y": [2, 5, 4, 1]}], lambda x, y: stats.spearmanr(x, y).statistic),
    "kappa de Cohen": ("statsmodels cohens_kappa", [{"a": [1, 1, 2, 2], "b": [1, 2, 2, 1]}, {"a": [1, 1, 1, 1, 2], "b": [1, 1, 1, 2, 2]}, {"a": [1, 1, 1, 1, 1, 2, 3, 3], "b": [1, 1, 1, 1, 2, 2, 3, 1]}], lambda a, b: cohens_kappa(to_table(np.array([a, b]).T)[0]).kappa),
    "t de muestras pareadas con datos ausentes": ("scipy.stats.ttest_rel con nan_policy=omit", [{"a": [3, 5, 4, 8], "b": [1, 4, 4, 5]}, {"a": [3, None, 4, 8, 7], "b": [1, 4, None, 5, 2]}, {"a": [None, 6, 9, 4], "b": [2, 5, 5, 3]}], lambda a, b: stats.ttest_rel(nan(a), nan(b), nan_policy="omit").statistic),
}
casos = {}
for nombre, (via, entradas, f) in VIAS.items():
    casos[nombre] = [{"id": "caso %d" % i, "kind": "healthy", "input": e, "expected": np.round(np.asarray(f(**e), float), 7).tolist(), "why": via} for i, e in enumerate(entradas, 1)]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "CASOS_DE_REFERENCIA.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump({"hecho_con": {"scipy": scipy.__version__, "statsmodels": statsmodels.__version__, "numpy": np.__version__}, "casos": casos}, f, indent=1, ensure_ascii=False)
