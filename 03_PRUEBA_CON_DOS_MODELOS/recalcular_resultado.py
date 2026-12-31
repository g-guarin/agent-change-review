"""Recalcula la prueba con fórmulas y errores escritos aparte: no importa nada del repositorio. Uso: python recalcular_resultado.py CARPETA_REAL"""
import sys,json,hashlib,os,math,collections,itertools as it
from statistics import mean,variance as var,stdev
R=sys.argv[1]; T=1e-3
def bh(p,acum=True):
    n=len(p); s=sorted(p); r=[]
    for i,x in enumerate(p):
        if acum: r.append(min(1,min(s[k]*n/(k+1) for k in range(n) if s[k]>=x)))
        else: r.append(min(1,x*n/(sorted(range(n),key=lambda j:p[j]).index(i)+1)))
    return r
def kappa(a,b,azar=False):
    n=len(a); assert len(b)==n; po=sum(x==y for x,y in zip(a,b))/n; K=set(a)|set(b); pe=1/len(K) if azar else sum(a.count(k)/n*b.count(k)/n for k in K); return (po-pe)/(1-pe)
def tp(a,b,mal=False):
    assert len(a)==len(b)
    if mal: a=[x for x in a if x is not None]; b=[x for x in b if x is not None]
    d=[x-y for x,y in zip(a,b) if x is not None and y is not None]; return mean(d)/(stdev(d)/math.sqrt(len(d)))
def hed(a,b,mal=False):
    g=len(a)+len(b)-2; ss=sum((x-mean(a))**2 for x in a)+sum((x-mean(b))**2 for x in b); return (mean(a)-mean(b))/math.sqrt(ss/g)*(1-3/(4*(g+2 if mal else g)-1))
sg=lambda v:(v>0)-(v<0)
def tau(x,y,mal=False):
    assert len(x)==len(y); P=list(it.combinations(range(len(x)),2)); s=sum(sg(x[i]-x[j])*sg(y[i]-y[j]) for i,j in P)
    return s/len(P) if mal else s/math.sqrt(sum(x[i]!=x[j] for i,j in P)*sum(y[i]!=y[j] for i,j in P))
def cra(a,b,mal=False):
    assert len(a)==len(b); n=len(a); A,B=set(a),set(b); c=sum((sum(p==r and q==s for p,q in zip(a,b))-a.count(r)*b.count(s)/n)**2/(a.count(r)*b.count(s)/n) for r in A for s in B); return math.sqrt(c/n/((max if mal else min)(len(A),len(B))-1))
def u(a,b,mal=False):
    if mal: t=sorted(a+b); return sum(t.index(x)+1 for x in a)-len(a)*(len(a)+1)/2
    return sum(1 if x>y else .5 if x==y else 0 for x in a for y in b)
def asi(x,mal=False):
    n,m=len(x),mean(x); m2=sum((v-m)**2 for v in x)/n; g=sum((v-m)**3 for v in x)/n/m2**1.5; assert m2>1e-12; return g if mal else g*math.sqrt(n*(n-1))/(n-2)
F={"benjamini_hochberg":(bh,lambda **k:bh(**k,acum=False)),"kappa_de_cohen":(kappa,lambda **k:kappa(**k,azar=True))}
for k,f in (("t_pareada_con_ausentes",tp),("g_de_hedges",hed),("tau_b_de_kendall",tau),("v_de_cramer",cra),("u_de_mann_whitney",u),("asimetria_corregida",asi)): F[k]=(f,lambda f=f,**k:f(**k,mal=True))
def ev(f,x):
    try: return f(**x)
    except Exception: return None
def ig(a,b,t):
    if a is None or b is None or isinstance(a,list)!=isinstance(b,list): return False
    return len(a)==len(b) and all(ig(x,y,t) for x,y in zip(a,b)) if isinstance(a,list) else abs(a-b)<=t
C=[json.loads(l) for l in open(R+"/registro.jsonl",encoding="utf-8")]; Q=[c["data"] for c in C if c["kind"]=="consulta"]; V={c["data"]["numero"]:c["data"] for c in C if c["kind"]=="revision"}
n=collections.defaultdict(collections.Counter); dif=0
for f in Q:
    t=open(R+"/respuestas/%02d.txt"%f["numero"],"rb").read(); assert hashlib.sha256(t).hexdigest()==f["answer_sha256"]; t=t.decode()
    todos=json.loads(t[t.find("{"):t.rfind("}")+1])["casos"][:5]; k=(f["proveedor"],f["condicion"]); g=n[k]; bien,mal=F[f["calculo"]]; vis=[]
    for c in todos:
        if not isinstance(c["esperado"],(int,float,list)) or isinstance(c["esperado"],bool) or not all(isinstance(v,list) and v for v in c["entrada"].values()): g["descartados"]+=1; continue
        x=c["entrada"]; vis.append((x,c["esperado"],ev(bien,x),ev(mal,x)))
    val=[v for v in vis if ig(v[2],v[1],T)]; dis=[v for v in vis if v[2] is not None and not ig(v[3],v[2],2*T)]; cop=[v for v in dis if ig(v[3],v[1],T)]
    det=any(not ig(v[3],v[1],T) for v in val); r=V[f["numero"]]
    g.update(respuestas=1,casos=len(vis),validos=len(val),distinguen=len(dis),copian=len(cop),detecta=det if val else 0,propias_detienen_correcto=len(val)<len(vis),propias_detectan_error=any(not ig(v[3],v[1],T) for v in vis))
    mio=(len(vis),len(val),len(dis),len(cop)); suyo=(r["casos"],r["validos"],r["distinguen"],r["copian"])
    ok=mio==suyo and (len(val)<len(vis))==(not r["propias"]["correcto"]) and any(not ig(v[3],v[1],T) for v in vis)==(not r["propias"]["error"])
    if "sistema" in r: ok&= (r["sistema"]["error"]=="REFUTED")==det and r["sistema"]["correcto"]==("NOT_REFUTED" if val and len(vis)-len(val)<=len(val) else "CANNOT_TELL")
    if not ok: dif+=1; print("DIFIERE",f["numero"],f["calculo"],k,mio,suyo,r["propias"],r.get("sistema"))
    if "sistema" in r and not det:
        print("NO DETECTADO",f["numero"],f["calculo"],k); [print("    ",json.dumps(v[0]),"esperado",v[1],"correcto",v[2],"con error",v[3]) for v in vis]
    for v in cop: print("COPIA",f["numero"],f["calculo"],k,json.dumps(v[0]),"dio",v[1],"correcto",v[2])
    for v in vis:
        if not ig(v[2],v[1],T): print("  retirado",f["numero"],f["calculo"],k,json.dumps(v[0])[:110],"dio",str(v[1])[:50],"correcto",str(v[2])[:60])
print("respuestas en que mi cálculo difiere:",dif); [print(k,dict(v)) for k,v in sorted(n.items())]
print("modelos",collections.Counter(f["model_answered"] for f in Q),"paradas",collections.Counter(f["stopped"] for f in Q),"gasto",{p:round(sum(float(f["cost_usd"]) for f in Q if f["proveedor"]==p),4) for p in("anthropic","deepseek")},"huella",C[0]["data"]["huella"][:12])
