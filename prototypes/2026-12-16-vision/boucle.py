"""Dexter in its intended closed loop: its own moves are fed back, the cursor is drawn in the frame. Counts where it really clicks."""
import json,io,time,pathlib,random,numpy as np,torch
from PIL import Image,ImageDraw
from dexter_server.runner import ModelRunner,Fire; from dexter_model.episode import PixelSize
R=pathlib.Path(__file__).resolve().parent; C=json.load(open(R/"cibles.json",encoding="utf-8")); random.seed(1)
S=random.sample([c for c in C if c["text"] is False],24)+random.sample([c for c in C if c["text"]],24)
K={"A":"link","BUTTON":"button","INPUT":"field","TEXTAREA":"field"}; IM={p:Image.open(R/"shots"/"anchors"/f"{p}-same.png").convert("RGB") for p in {c["page"] for c in S}}
m=ModelRunner.load(R/"Dexter-1-0.8B","cuda:0",(PixelSize(1920,1080),)); k=m.checkpoint; n=k.n_history_cursor_states
def frame(p,x,y):
    i=IM[p].copy(); x,y=x*1920,y*1080; ImageDraw.Draw(i).polygon([(x,y),(x,y+17),(x+4,y+13),(x+7,y+19),(x+10,y+18),(x+7,y+12),(x+12,y+12)],fill="black",outline="white"); b=io.BytesIO(); i.save(b,"JPEG",quality=90); return b.getvalue()
out=[]; T=[]
for c in S:
    h=[[.5,.5,0,0,0]]*n; t=100.; f=[frame(c["page"],.5,.5)]*3; hit=None; b=c["box"]; near=1e9
    for s in range(16):
        q=time.perf_counter(); r=m.run(Fire([f[-3],f[-1]],h[-n:],[t-(n-1-i)/k.control_hz for i in range(n)],99.9,f'Click the "{c["label"]}" {K.get(c["tag"],"item")}')); T.append((time.perf_counter()-q)*1000)
        a=np.asarray(r.actions)[:k.chunk_size]; rows=[[float(v[0]),float(v[1]),float(v[2]>.5),float(v[3]>.5),0.] for v in a]; h+=rows; t+=len(rows)/k.control_hz; f.append(frame(c["page"],*rows[-1][:2]))
        near=min(near,min(np.hypot(v[0]*1920-(b[0]+b[2])/2,v[1]*1080-(b[1]+b[3])/2) for v in rows))
        d=next((v for v in rows if v[2]),None)
        if d: hit=d; break
    out.append("no click" if hit is None else "right" if b[0]<=hit[0]*1920<=b[2] and b[1]<=hit[1]*1080<=b[3] else "wrong"); c["steps"]=s+1; c["near"]=near
for nme,v in(("icon",slice(0,24)),("text",slice(24,48))): o=out[v]; print(f"dexter loop {nme}: "+"  ".join(f"{q} {o.count(q)}/24" for q in("right","wrong","no click")),"| steps to click, median",np.median([c["steps"] for c,r in zip(S[v],o) if r!="no click"] or [0]),"| closest approach px, median",round(float(np.median([c["near"] for c in S[v]]))))
print(f"{np.median(T):.0f} ms per step")
