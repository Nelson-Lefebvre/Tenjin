"""Text first, small model only when the text method refuses. Contours pull the model's point onto a real box."""
import io,contextlib,json,numpy as np
with contextlib.redirect_stdout(io.StringIO()): exec(open("lire.py",encoding="utf-8").read())
from bench import cv
H=[o["p"][0] for o in json.load(open(R/"holo_court.json"))]; B={p:np.array(cv(i)) for p,i in P.items()}
def inside(q,c,m=2): b=c["box"]; return q is not None and b[0]-m<=q[0]<=b[2]+m and b[1]-m<=q[1]<=b[3]+m
def snap(q,bx,far=25):
    a=(bx[:,2]-bx[:,0])*(bx[:,3]-bx[:,1]); dx=np.maximum(np.maximum(bx[:,0]-q[0],q[0]-bx[:,2]),0); dy=np.maximum(np.maximum(bx[:,1]-q[1],q[1]-bx[:,3]),0); d=np.hypot(dx,dy); i=np.lexsort((a,d.round()))[0]
    return ((bx[i,0]+bx[i,2])/2,(bx[i,1]+bx[i,3])/2) if d[i]<=far else q
tx=[find(W[c["page"]],c["label"]) for c in C]; ho=[None if h is None else (h[0]*1920,h[1]*1080) for h in H]; sn=[None if h is None else snap(h,B[c["page"]]) for h,c in zip(ho,C)]
mix=[t or h for t,h in zip(tx,ho)]; mixs=[t or h for t,h in zip(tx,sn)]
agree=[t if t and h and np.hypot(t[0]-h[0],t[1]-h[1])<40 else None for t,h in zip(tx,ho)]
for n,v in (("text only",tx),("holo only",ho),("holo + contours",sn),("text, then holo",mix),("text, then holo + contours",mixs),("only if both agree",agree)):
    f=lambda g:(lambda w:f"right {np.mean([inside(q,c) for q,c in w]):4.0%} refused {np.mean([q is None for q,_ in w]):4.0%} wrong {np.mean([q is not None and not inside(q,c) for q,c in w]):4.0%}")([(q,c) for q,c in zip(v,C) if g(c)])
    print(f"{n:27} all: {f(lambda c:1)} | icons: {f(lambda c:c['text'] is False)}")
print("model needed for",f"{np.mean([t is None for t in tx]):.0%}","of the requests")
print("both agree:",sum(q is not None for q in agree),"of which wrong:",sum(q is not None and not inside(q,c) for q,c in zip(agree,C)))
