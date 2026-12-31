"""Contrasta las ocho referencias y los ocho códigos anteriores con SciPy y statsmodels. Necesita numpy, scipy y statsmodels; el resto del repositorio, no."""
import os, sys, math, random, warnings
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "independent-change-check", "src")]
from calculos import CALCULOS, recibe
from independent_change_check.unchanged import inputs, problem
import numpy as np
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.inter_rater import cohens_kappa
warnings.filterwarnings("ignore")
def tab(a,b): 
    r,c=sorted(set(a)),sorted(set(b)); return np.array([[sum(p==i and q==j for p,q in zip(a,b)) for j in c] for i in r])
def kap(a,b):
    k=sorted(set(a)|set(b)); return cohens_kappa(np.array([[sum(p==i and q==j for p,q in zip(a,b)) for j in k] for i in k])).kappa
def par(a,b):
    d=[(x,y) for x,y in zip(a,b) if x is not None and y is not None]; return stats.ttest_rel(*zip(*d)).statistic
def hed(a,b):
    gl=len(a)+len(b)-2; t=stats.ttest_ind(a,b).statistic; return t*math.sqrt(1/len(a)+1/len(b))*(1-3/(4*gl-1))
BIB={"benjamini_hochberg":lambda p:list(multipletests(p,method="fdr_bh")[1]),"kappa_de_cohen":kap,"t_pareada_con_ausentes":par,"g_de_hedges":hed,"tau_b_de_kendall":lambda x,y:stats.kendalltau(x,y).statistic,
 "v_de_cramer":lambda a,b:stats.contingency.association(tab(a,b),method="cramer"),"u_de_mann_whitney":lambda a,b:stats.mannwhitneyu(a,b).statistic,"asimetria_corregida":lambda x:stats.skew(x,bias=False)}
def corre(s): e={}; exec(s,e); return e["f"]
mal=0
for k,c in CALCULOS.items():
    assert problem(recibe(c)) is None
    fs={v:corre(c[v]) for v in ("antes","error","correcto","referencia")}; n=dif=0; peor=dict.fromkeys(("antes","correcto","referencia"),0)
    for s in range(10):
        for e in inputs(recibe(c),"ref%d"%s):
            try: w=np.atleast_1d(np.array(BIB[k](**e),float)); a={v:np.atleast_1d(np.array(f(**e),float)) for v,f in fs.items()}
            except Exception: continue
            if not np.all(np.isfinite(w)) or not all(np.all(np.isfinite(x)) for x in a.values()): continue
            n+=1; dif+=bool(np.max(np.abs(a["error"]-w))>0.002)
            for v in peor: peor[v]=max(peor[v],float(np.max(np.abs(a[v]-w)/np.maximum(1,np.abs(w)))))
    ok=max(peor.values())<1e-9; mal+=not ok
    print("%-24s %4d entradas; mayor diferencia con la biblioteca %.1e; el error se nota en %3.0f %%  %s"%(k,n,max(peor.values()),100*dif/n,"BIEN" if ok else "MAL %r"%peor))
sys.exit(mal)
