"""Where do Holo's 2 seconds go, and what does a smaller picture cost in accuracy? Then: which mix of methods is best?"""
import json,time,re,pathlib,numpy as np,torch
from PIL import Image
from transformers import AutoProcessor,AutoModelForImageTextToText
R=pathlib.Path(__file__).resolve().parent; C=json.load(open(R/"cibles.json",encoding="utf-8")); K={"A":"link","BUTTON":"button","INPUT":"field","TEXTAREA":"field"}
src=open(R/"viser.py",encoding="utf-8").read(); S=re.search(r"S='(.*?)'\n",src).group(1)
IM={p:Image.open(R/"shots"/"anchors"/f"{p}-same.png").convert("RGB") for p in {c["page"] for c in C}}
P=AutoProcessor.from_pretrained(R/"Holo-3.1-0.8B"); M=AutoModelForImageTextToText.from_pretrained(R/"Holo-3.1-0.8B",dtype=torch.bfloat16,attn_implementation="sdpa").to("cuda:0").eval()
def ask(c,im,new=32):
    q=f'Localize an element on the GUI image according to the provided target and output a click position.\n * You must output a valid JSON following the format: {S}\n Your target is:\n{c["label"]} ({K.get(c["tag"],"item")})'
    b=P.apply_chat_template([{"role":"user","content":[{"type":"image","image":im},{"type":"text","text":q}]}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors="pt",enable_thinking=False).to("cuda:0",torch.bfloat16)
    torch.cuda.synchronize(); t=time.perf_counter()
    with torch.inference_mode(): o=M.generate(**b,max_new_tokens=new,do_sample=False)
    torch.cuda.synchronize(); ms=(time.perf_counter()-t)*1000; o=o[0][b["input_ids"].shape[1]:]; n=re.findall(r"\d+",P.decode(o,skip_special_tokens=True)); return ([int(n[0])/1000,int(n[1])/1000] if len(n)>1 else None),ms,b["input_ids"].shape[1],len(o)
sub=C[::4]; ask(C[0],IM[C[0]["page"]])
for s in (1,.67,.5):
    I={p:i.resize((int(1920*s),int(1080*s)),Image.LANCZOS) for p,i in IM.items()}; r=[ask(c,I[c["page"]]) for c in sub]; one=[ask(c,I[c["page"]],1)[1] for c in sub[:12]]
    ok=[bool(p) and c["box"][0]<=p[0]*1920<=c["box"][2] and c["box"][1]<=p[1]*1080<=c["box"][3] for (p,*_),c in zip(r,sub)]
    print(f"picture x{s}: right {np.mean(ok):.0%} of {len(sub)} | total {np.median([x[1] for x in r]):.0f} ms, first token {np.median(one):.0f} ms | {r[0][2]} tokens read, {np.median([x[3] for x in r]):.0f} written",flush=True)
