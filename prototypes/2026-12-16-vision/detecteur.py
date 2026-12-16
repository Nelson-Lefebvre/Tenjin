import torch,json,time,argparse,pathlib,sys,collections,numpy as np
from PIL import Image
P=pathlib.Path(__file__).resolve().parent/"shots"
torch.serialization.add_safe_globals([argparse.Namespace])
try: ck=torch.load("model.pth",map_location="cpu",weights_only=True)  # never unpickle arbitrary code
except Exception as e: print("weights_only refused:",str(e)[:400]); sys.exit(1)
print(list(ck)[:8]); a=ck.get("args"); print({k:v for k,v in vars(a).items() if k in("resolution","num_classes","encoder","num_queries","dec_layers","class_names")} if a else None)
sd=ck.get("model",ck); print("classes out",sd["class_embed.bias"].shape)
torch.save({k:ck[k] for k in ck if k in("model","args")},"clean.pth")
from rfdetr import RFDETRMedium
m=RFDETRMedium(pretrain_weights=str(pathlib.Path("clean.pth").resolve()),num_classes=sd["class_embed.bias"].shape[0]-1,**({"resolution":a.resolution} if a and getattr(a,"resolution",None) else {}))
try: m.optimize_for_inference()
except Exception as e: print("no optimize:",str(e)[:100])
out={}
for th in (.35,.2):
    for f in sorted(P.glob("*.png")):
        im=Image.open(f).convert("RGB"); m.predict(im,threshold=th); ts=[]
        for _ in range(5): t=time.perf_counter(); d=m.predict(im,threshold=th); ts.append((time.perf_counter()-t)*1000)
        out.setdefault(str(th),{})[f.stem]={"boxes":d.xyxy.tolist(),"ms":float(np.median(ts))}
    print(th,{k:(len(v["boxes"]),round(v["ms"])) for k,v in out[str(th)].items()})
print("VRAM peak MB",torch.cuda.max_memory_allocated()//2**20)
json.dump(out[sys.argv[1] if len(sys.argv)>1 else "0.35"],open(P/"det.json","w")); json.dump(out,open(P/"det_all.json","w"))
