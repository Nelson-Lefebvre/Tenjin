"""Aim without any model: read the screen once, find the words asked for, refuse when unsure."""
import json,time,asyncio,difflib,re,unicodedata,pathlib,numpy as np,cv2
from bench import eng,BitmapPixelFormat,SoftwareBitmap,DataWriter
R=pathlib.Path(__file__).resolve().parent; C=json.load(open(R/"cibles.json",encoding="utf-8"))
nz=lambda s:re.sub(r"[^a-z0-9]+"," ",unicodedata.normalize("NFKD",s.lower()).encode("ascii","ignore").decode()).strip()
def words(im,k=1.5):
    im=cv2.cvtColor(cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2BGRA); w=DataWriter(); w.write_bytes(im.tobytes()); sb=SoftwareBitmap.create_copy_from_buffer(w.detach_buffer(),BitmapPixelFormat.BGRA8,im.shape[1],im.shape[0])
    async def go(): return await eng.recognize_async(sb)
    return [[(nz(x.text),[x.bounding_rect.x/k,x.bounding_rect.y/k,(x.bounding_rect.x+x.bounding_rect.width)/k,(x.bounding_rect.y+x.bounding_rect.height)/k]) for x in l.words] for l in asyncio.run(go()).lines]
def find(L,label,th=.84,gap=.06):
    q=nz(label); n=len(q.split()); c=[]
    if not q: return None
    for l in L:
        for i in range(len(l)):
            for j in range(max(i+1,i+n-1),min(len(l),i+n+1)+1):
                s=" ".join(t for t,_ in l[i:j] if t); r=difflib.SequenceMatcher(None,q,s).ratio()
                alone=(i==0 or l[i][1][0]-l[i-1][1][2]>8)+(j==len(l) or l[j][1][0]-l[j-1][1][2]>8)   # a label stands apart, a word in a sentence does not
                if r>=th: b=[p for _,p in l[i:j]]; c.append((r+.04*alone,(min(p[0] for p in b)+max(p[2] for p in b))/2,(min(p[1] for p in b)+max(p[3] for p in b))/2))
    c.sort(reverse=True)
    if not c: return None
    far=[k for k in c[1:] if abs(k[1]-c[0][1])>12 or abs(k[2]-c[0][2])>8]
    return None if far and far[0][0]>c[0][0]-gap else c[0][1:]
P={p:cv2.imread(str(R/"shots"/"anchors"/f"{p}-same.png")) for p in {c["page"] for c in C}}; W={}; tr=[]
for p,i in P.items(): words(i); t=time.perf_counter(); W[p]=words(i); tr.append((time.perf_counter()-t)*1000)
res=[]; tf=[]
for c in C:
    t=time.perf_counter(); q=find(W[c["page"]],c["label"]); tf.append((time.perf_counter()-t)*1000); b=c["box"]; res.append("refused" if q is None else "right" if b[0]-2<=q[0]<=b[2]+2 and b[1]-2<=q[1]<=b[3]+2 else "wrong")
for n,g in (("all",lambda c:1),("text",lambda c:c["text"]),("icon",lambda c:c["text"] is False)):
    v=[r for r,c in zip(res,C) if g(c)]; print(f"{n:5} n={len(v):3} "+"  ".join(f"{k} {v.count(k)/len(v):.0%}" for k in("right","refused","wrong")))
print("wrong:",[(c["page"],c["label"]) for r,c in zip(res,C) if r=="wrong"][:12]); print(f"read the whole screen {np.median(tr):.0f} ms, find one label {np.median(tf):.1f} ms")
im=P["github"]; b=im.copy(); b[300:340,600:800]=0
for s in (1,4):
    x,y=np.ascontiguousarray(im[::s,::s]),np.ascontiguousarray(b[::s,::s]); ts=[]
    for _ in range(40):
        t=time.perf_counter(); m=cv2.cvtColor(cv2.absdiff(x,y),cv2.COLOR_BGR2GRAY)>12; ys,xs=np.where(m); box=[xs.min()*s,ys.min()*s,xs.max()*s,ys.max()*s]; ts.append((time.perf_counter()-t)*1000)
    print(f"what changed, 1 pixel in {s}: {np.median(ts):.2f} ms, area {[int(v) for v in box]}")
