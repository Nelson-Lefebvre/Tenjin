"""Throwaway: does reading less pixels make the local model faster? full page, 1/2 size, only a 640x400 zone."""
import base64,io,json,sys,time,urllib.request
from PIL import Image
f=sys.argv[1]; im=Image.open(f).convert("RGB"); print(im.size)
def ask(p,n):
    b=io.BytesIO(); p.save(b,"PNG"); t=time.perf_counter()
    r=json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat",json.dumps({"model":"qwen3.5:9b","think":False,"stream":False,"messages":[{"role":"user","content":f"[{n}] One word: is a menu open? yes or no","images":[base64.b64encode(b.getvalue()).decode()]}],"options":{"num_predict":4}}).encode()),timeout=99))
    return time.perf_counter()-t,r["prompt_eval_count"]
ask(im,0)
for name,p in (("full",im),("half",im.resize((im.width//2,im.height//2))),("zone 640x400",im.crop((300,100,940,500))),("zone 320x200",im.crop((300,100,620,300)))):
    r=sorted(ask(p,i) for i in range(1,6)); print(name,f"{r[2][0]*1000:.0f} ms",r[2][1],"tokens")
