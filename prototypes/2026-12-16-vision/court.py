"""Holo answers with digits only: the JSON around them is ours."""
import re,pathlib; R=pathlib.Path(__file__).resolve().parent
exec(open(R/"vitesse.py",encoding="utf-8").read().split("def ask(")[0])
from transformers import StoppingCriteria
tk=P.tokenizer; mid=tk(', "y": ',add_special_tokens=False,return_tensors="pt").input_ids.to("cuda:0")
def ask(c):
    q=f'Localize an element on the GUI image according to the provided target and output a click position.\n * You must output a valid JSON following the format: {S}\n Your target is:\n{c["label"]} ({K.get(c["tag"],"item")})'
    t=time.perf_counter(); b=P.apply_chat_template([{"role":"user","content":[{"type":"image","image":IM[c["page"]]},{"type":"text","text":q}]}],tokenize=False,add_generation_prompt=True,enable_thinking=False)
    b=P(text=[b+'{"x": '],images=[IM[c["page"]]],return_tensors="pt").to("cuda:0",torch.bfloat16); L=b["input_ids"].shape[1]
    class End(StoppingCriteria):
        def __call__(s,ids,scores,**k): return bool(re.search(r"\d+\D+\d+\D",tk.decode(ids[0][L:])) )
    with torch.inference_mode(): o=M.generate(**b,max_new_tokens=16,do_sample=False,stopping_criteria=[End()])
    s=tk.decode(o[0][L:]); n=re.findall(r"\d+",s.replace('"y"',"")); return ([int(n[0])/1000,int(n[1])/1000] if len(n)>1 else None),(time.perf_counter()-t)*1000,len(o[0])-L
ask(C[0]); r=[ask(c) for c in C]; json.dump([{"p":[x[0]],"ms":x[1]} for x in r],open(R/"holo_court.json","w"))
ok=[bool(p) and c["box"][0]<=p[0]*1920<=c["box"][2] and c["box"][1]<=p[1]*1080<=c["box"][3] for (p,*_),c in zip(r,C)]
print(f"short answer: right {np.mean(ok):.0%} of {len(C)} | {np.median([x[1] for x in r]):.0f} ms all included | {np.median([x[2] for x in r]):.0f} tokens written")
