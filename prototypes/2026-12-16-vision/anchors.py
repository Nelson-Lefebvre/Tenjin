"""Learned recipe, no accessibility tree: find a known element again by its picture. Wrong click = worst outcome, refusing is fine."""
import json,sys,time,pathlib,numpy as np,cv2
from playwright.sync_api import sync_playwright
from pages import P,JS
H=pathlib.Path("shots/anchors"); H.mkdir(exist_ok=True)
ID=JS.replace("text:(e.innerText||'').trim().length>0","key:e.tagName+'|'+(e.getAttribute('href')||'')+'|'+(e.innerText||e.getAttribute('aria-label')||e.title||'').trim().slice(0,80)")
V={"same":{}, "scrolled":{"scroll":137}, "narrower":{"w":1600}, "zoom 110%":{"zoom":1.1}, "dark mode":{"dark":1}}
def shoot():
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome")
        for n in ("github","wikipedia","pydocs","vscode","excalidraw"):
            for v,o in V.items():
                g=b.new_page(viewport={"width":o.get("w",1920),"height":1080},locale="en-US",color_scheme="dark" if o.get("dark") else "light"); g.goto(P[n],wait_until="load",timeout=45000); g.wait_for_timeout(3500)
                if "zoom" in o: g.evaluate("z=>document.body.style.zoom=z",o["zoom"])
                if "scroll" in o: g.mouse.move(900,600); g.mouse.wheel(0,o["scroll"])
                g.wait_for_timeout(900); f=H/f"{n}-{v.replace('%','')}"; g.screenshot(path=f"{f}.png"); pathlib.Path(f"{f}.json").write_text(json.dumps(g.evaluate(ID))); g.close()
        b.close()
def uniq(E):
    k=[e["key"] for e in E]; return {e["key"]:e["box"] for e in E if k.count(e["key"])==1}
def find(im,t,scales=(1.0,)):
    best=[]
    for s in scales:
        u=t if s==1 else cv2.resize(t,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
        r=cv2.matchTemplate(im,u,cv2.TM_CCOEFF_NORMED); _,m,_,l=cv2.minMaxLoc(r); h,w=u.shape[:2]
        r[max(0,l[1]-h//2):l[1]+h//2+1,max(0,l[0]-w//2):l[0]+w//2+1]=-1; best.append((m,float(r.max()),l[0]+w/2,l[1]+h/2))
    return max(best)
if "--shoot" in sys.argv: shoot()
for label,pad,scales in (("tight crop",2,(1.0,)),("crop + surroundings",14,(1.0,)),("crop + surroundings, 3 sizes",14,(.91,1.0,1.1))):
    print("\n"+label)
    for v in V:
        R=dict(right=0,wrong=0,refused=0); ts=[]
        for n in ("github","wikipedia","pydocs","vscode","excalidraw"):
            a=cv2.imread(str(H/f"{n}-same.png"),0); b=cv2.imread(str(H/f"{n}-{v.replace('%','')}.png"),0); A=uniq(json.loads((H/f"{n}-same.json").read_text())); B=uniq(json.loads((H/f"{n}-{v.replace('%','')}.json").read_text()))
            for k in [k for k in A if k in B][:40]:
                x0,y0,x1,y1=[int(q) for q in A[k]]; t=a[max(0,y0-pad):y1+pad,max(0,x0-pad):x1+pad]
                if t.std()<4: R["refused"]+=1; continue
                s=time.perf_counter(); m,second,cx,cy=find(b,t,scales); ts.append((time.perf_counter()-s)*1000)
                if m<.9 or second>m-.05: R["refused"]+=1; continue
                q=B[k]; R["right" if q[0]<=cx<=q[2] and q[1]<=cy<=q[3] else "wrong"]+=1
        N=sum(R.values()); print(f"  {v:10} n={N:3}  right {R['right']/N:4.0%}  refused {R['refused']/N:4.0%}  WRONG {R['wrong']/N:4.1%} ({R['wrong']})  {np.median(ts):.0f} ms")
print("\ntarget absent (picture searched in another site), tight crop")
N=w=0; pages=("github","wikipedia","pydocs","vscode","excalidraw")
for n in pages:
    a=cv2.imread(str(H/f"{n}-same.png"),0); A=uniq(json.loads((H/f"{n}-same.json").read_text()))
    for o in pages:
        if o==n: continue
        b=cv2.imread(str(H/f"{o}-same.png"),0)
        for k in list(A)[:25]:
            x0,y0,x1,y1=[int(q) for q in A[k]]; t=a[max(0,y0-2):y1+2,max(0,x0-2):x1+2]
            if t.std()<4: continue
            m,second,_,_=find(b,t); N+=1; w+=m>=.9 and second<=m-.05
print(f"  n={N}  would click something anyway: {w} ({w/N:.1%})")
