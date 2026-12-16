"""Can an element be found from pixels alone, without an LLM? Ground truth = the page's own clickable boxes."""
import asyncio,json,time,sys,pathlib,numpy as np,cv2
from PIL import Image
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import SoftwareBitmap,BitmapPixelFormat
from winrt.windows.storage.streams import DataWriter
H=pathlib.Path(__file__).parent/"shots"; PAGES=["github","wikipedia","hn","pydocs","osm","vscode","excalidraw"]
eng=OcrEngine.try_create_from_language(Language("fr-FR"))
def ocr(im,scale=1.0):
    if scale!=1: im=cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
    a=cv2.cvtColor(im,cv2.COLOR_BGR2BGRA); w=DataWriter(); w.write_bytes(a.tobytes())
    sb=SoftwareBitmap.create_copy_from_buffer(w.detach_buffer(),BitmapPixelFormat.BGRA8,a.shape[1],a.shape[0])
    async def go(): return await eng.recognize_async(sb)
    out=[]
    for l in asyncio.run(go()).lines:
        ws=[(x.bounding_rect,x.text) for x in l.words]; run=[]
        def flush():
            if run: out.append([min(r.x for r,_ in run)/scale,min(r.y for r,_ in run)/scale,max(r.x+r.width for r,_ in run)/scale,max(r.y+r.height for r,_ in run)/scale])
        for r,t in ws:  # split a line where the gap is wide: separate links
            if run and r.x-(run[-1][0].x+run[-1][0].width)>1.1*r.height: flush(); run=[]
            run.append((r,t))
        flush()
    return out
def cv(im):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); e=cv2.morphologyEx(g,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)); _,b=cv2.threshold(e,18,255,cv2.THRESH_BINARY)
    out=[]
    for k in ((3,3),(9,3)):  # icons, then words joined into labels
        n,_,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones(k[::-1],np.uint8)),connectivity=8)
        out+=[[x,y,x+w,y+h] for x,y,w,h,a in st[1:] if 8<=w<=700 and 8<=h<=90]
    return dedup(out)
def dedup(B,t=.8):
    if not B: return []
    B=np.array(B,float); keep=[]; order=np.argsort((B[:,2]-B[:,0])*(B[:,3]-B[:,1]))
    for i in order:
        if not keep or iou(B[i],B[keep]).max()<t: keep.append(i)
    return B[keep].tolist()
def iou(b,A):
    w=np.clip(np.minimum(b[2],A[:,2])-np.maximum(b[0],A[:,0]),0,None); h=np.clip(np.minimum(b[3],A[:,3])-np.maximum(b[1],A[:,1]),0,None); i=w*h
    return i/((b[2]-b[0])*(b[3]-b[1])+(A[:,2]-A[:,0])*(A[:,3]-A[:,1])-i)
def score(B,G):
    """hit: clicking the box centre lands in the element, and the box is not a whole panel."""
    if not len(B): return np.zeros(len(G),bool),0
    B=np.array(B,float); c=(B[:,:2]+B[:,2:])/2; ar=(B[:,2]-B[:,0])*(B[:,3]-B[:,1]); hit=[]; used=np.zeros(len(B),bool)
    for g in G:
        x0,y0,x1,y1=g["box"]; m=(c[:,0]>=x0)&(c[:,0]<=x1)&(c[:,1]>=y0)&(c[:,1]<=y1)&(ar<=4*(x1-x0)*(y1-y0)); hit.append(m.any()); used|=m
    return np.array(hit),used.mean()
if __name__=="__main__":
    det=json.loads((H/"det.json").read_text()) if (H/"det.json").exists() else {}
    M={"ocr":ocr,"ocr x1.5":lambda i:ocr(i,1.5),"cv":cv}; T={}; 
    for n in PAGES:
        im=cv2.imread(str(H/f"{n}.png")); G=json.loads((H/f"{n}.json").read_text()); R={}
        for m,f in M.items():
            f(im); ts=[]
            for _ in range(3): t=time.perf_counter(); R[m]=f(im); ts.append((time.perf_counter()-t)*1000)
            T.setdefault(m,{"hit":[],"prec":[],"ms":[],"n":[]})["ms"].append(np.median(ts))
        if n in det: R["detr"]=det[n]["boxes"]; T.setdefault("detr",{"hit":[],"prec":[],"ms":[],"n":[]})["ms"].append(det[n]["ms"]); R["detr+ocr x1.5"]=dedup(R["detr"]+R["ocr x1.5"]); T.setdefault("detr+ocr x1.5",{"hit":[],"prec":[],"ms":[],"n":[]})["ms"].append(det[n]["ms"]+T["ocr x1.5"]["ms"][-1])
        R["ocr x1.5+cv"]=dedup(R["ocr x1.5"]+R["cv"]); T.setdefault("ocr x1.5+cv",{"hit":[],"prec":[],"ms":[],"n":[]})["ms"].append(T["ocr x1.5"]["ms"][-1]+T["cv"]["ms"][-1])
        txt=np.array([g["text"] for g in G]); line=[]
        for m,B in R.items():
            h,p=score(B,G); T[m]["hit"].append((h,txt)); T[m]["prec"].append(p); T[m]["n"].append(len(B)); line.append(f"{m} {h.mean():.0%}")
        print(f"{n:11} {len(G):4} targets |"," | ".join(line))
    print()
    for m,d in T.items():
        h=np.concatenate([a for a,_ in d["hit"]]); t=np.concatenate([b for _,b in d["hit"]])
        print(f"{m:16} recall {h.mean():4.0%}  text {h[t].mean():4.0%}  icons {h[~t].mean():4.0%}  useful boxes {np.mean(d['prec']):4.0%}  boxes {np.mean(d['n']):5.0f}  {np.median(d['ms']):6.0f} ms")
    # what changed? look only there
    im=cv2.imread(str(H/"github.png")); b=im.copy(); b[300:340,600:800]=0; ts=[]
    for _ in range(20):
        t=time.perf_counter(); d=cv2.absdiff(im,b).max(axis=2); tiles=cv2.resize((d>12).astype(np.uint8)*255,(60,34),interpolation=cv2.INTER_AREA)>0; ts.append((time.perf_counter()-t)*1000)
    t=time.perf_counter(); ocr(im[280:360,580:820]); print(f"\ndiff of two 1080p frames {np.median(ts):.1f} ms, {tiles.sum()} of {tiles.size} tiles changed; OCR of the changed area only {(time.perf_counter()-t)*1000:.0f} ms")
