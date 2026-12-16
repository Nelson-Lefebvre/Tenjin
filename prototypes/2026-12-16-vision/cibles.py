"""Build the aiming test: one screenshot, one sentence, one true box. Labels that appear once on the page only."""
import json,pathlib
H=pathlib.Path(__file__).resolve().parent/"shots"; A=H/"anchors"; out=[]
for p in ("github","wikipedia","pydocs","vscode","excalidraw"):
    E=json.loads((A/f"{p}-same.json").read_text()); T=json.loads((H/f"{p}.json").read_text()); T=T if isinstance(T,list) else T.get("targets",T)
    lab=[e["key"].split("|",2)[2].split("\n")[0].strip() for e in E]
    for e,l in zip(E,lab):
        if not l or lab.count(l)!=1 or len(l)>60: continue
        near=min(T,key=lambda t:sum(abs(a-b) for a,b in zip(t["box"],e["box"]))); d=sum(abs(a-b) for a,b in zip(near["box"],e["box"]))
        out.append({"page":p,"label":l,"box":e["box"],"text":near.get("text") if d<8 else None,"tag":e["key"].split("|")[0]})
json.dump(out,open(pathlib.Path(__file__).parent/"cibles.json","w",encoding="utf-8"),ensure_ascii=False)
import collections; print(len(out),collections.Counter((o["page"]) for o in out),collections.Counter(str(o["text"]) for o in out)); print([o["label"] for o in out if o["text"] is False][:25])
