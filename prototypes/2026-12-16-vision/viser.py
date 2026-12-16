"""Where to click, from pixels and one sentence. Cursor starts at the centre. usage: viser.py holo|dexter"""
import sys,json,time,io,re,pathlib,numpy as np,torch
from PIL import Image
R=pathlib.Path(__file__).resolve().parent; A=R/"shots"/"anchors"; C=json.load(open(R/"cibles.json",encoding="utf-8")); who=sys.argv[1]
K={"A":"link","BUTTON":"button","INPUT":"field","TEXTAREA":"field"}
IM={p:Image.open(A/f"{p}-same.png").convert("RGB") for p in {c["page"] for c in C}}
if who=="dexter":
    from dexter_server.runner import ModelRunner,Fire; from dexter_model.episode import PixelSize
    m=ModelRunner.load(R/"Dexter-1-0.8B","cuda:0",(PixelSize(1920,1080),)); k=m.checkpoint; print(k)
    J={}
    for p,i in IM.items(): b=io.BytesIO(); i.save(b,"JPEG",quality=90); J[p]=b.getvalue()
    def fire(c,xy):
        n=k.n_history_cursor_states; t0=100.; return m.run(Fire([J[c["page"]]]*2,[[xy[0],xy[1],0,0,0]]*n,[t0-(n-1-i)*k.history_stride/k.control_hz for i in range(n)],t0-.2,f'Click the "{c["label"]}" {K.get(c["tag"],"item")}'))
    def aim(c):
        a=fire(c,(.5,.5)).pointer_xy; t=time.perf_counter(); b=fire(c,a).pointer_xy; return [a,b]
else:
    from transformers import AutoProcessor,AutoModelForImageTextToText
    P=AutoProcessor.from_pretrained(R/"Holo-3.1-0.8B"); M=AutoModelForImageTextToText.from_pretrained(R/"Holo-3.1-0.8B",dtype=torch.bfloat16,attn_implementation="sdpa").to("cuda:0").eval()
    S='{"properties": {"x": {"description": "The x coordinate, normalized between 0 and 1000.", "maximum": 1000, "minimum": 0, "type": "integer"}, "y": {"description": "The y coordinate, normalized between 0 and 1000.", "maximum": 1000, "minimum": 0, "type": "integer"}}, "required": ["x", "y"], "type": "object"}'
    def aim(c):
        q=f'Localize an element on the GUI image according to the provided target and output a click position.\n * You must output a valid JSON following the format: {S}\n Your target is:\n{c["label"]} ({K.get(c["tag"],"item")})'
        b=P.apply_chat_template([{"role":"user","content":[{"type":"image","image":IM[c["page"]]},{"type":"text","text":q}]}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors="pt",enable_thinking=False).to("cuda:0",torch.bfloat16)
        with torch.inference_mode(): o=M.generate(**b,max_new_tokens=32,do_sample=False)
        s=P.decode(o[0][b["input_ids"].shape[1]:],skip_special_tokens=True); n=re.findall(r"\d+",s); return [(int(n[0])/1000,int(n[1])/1000) if len(n)>1 else None]
aim(C[0]); aim(C[1]); out=[]
for c in C:
    torch.cuda.synchronize(); t=time.perf_counter(); a=aim(c); out.append({"p":a,"ms":(time.perf_counter()-t)*1000/len(a)})
json.dump(out,open(R/f"{who}.json","w")); print("VRAM peak MB",torch.cuda.max_memory_allocated()//2**20)
for i in range(len(out[0]["p"])):
    ok=[bool(o["p"][i]) and c["box"][0]<=o["p"][i][0]*1920<=c["box"][2] and c["box"][1]<=o["p"][i][1]*1080<=c["box"][3] for o,c in zip(out,C)]
    f=lambda g:(lambda v:f"{sum(v)}/{len(v)} {sum(v)/max(1,len(v)):.0%}")([o for o,c in zip(ok,C) if g(c)])
    print(f"{who} pass {i+1}: all {f(lambda c:1)} | text {f(lambda c:c['text'])} | icon {f(lambda c:c['text'] is False)} | "+" ".join(f"{p} {f(lambda c:c['page']==p)}" for p in IM))
print(f"{np.median([o['ms'] for o in out]):.0f} ms per call")
