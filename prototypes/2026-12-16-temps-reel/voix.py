"""Throwaway: French speech to text locally, then first action of the local model from a text list, all on one GPU."""
import os,sys,time,json,statistics as st,pathlib,urllib.request,subprocess,wave
H=pathlib.Path(__file__).parent; sp=pathlib.Path(sys.prefix)/"Lib/site-packages/nvidia"
for d in ("cublas","cudnn"): os.add_dll_directory(str(sp/d/"bin")); os.environ["PATH"]=str(sp/d/"bin")+os.pathsep+os.environ["PATH"]
from faster_whisper import WhisperModel
t=time.perf_counter(); m=WhisperModel(str(next((H/"hf/hub").glob("models--*/snapshots/*"))),device="cuda",compute_type="int8_float16"); print(f"speech model load {time.perf_counter()-t:.1f}s")
ref=(H/"texte.txt").read_text(encoding="utf-8-sig").splitlines(); ts=[]
import numpy as np
def pcm(i):
    w=wave.open(str(H/f"{i}.wav")); a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768; n=int(len(a)*16000/w.getframerate())
    return np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a).astype(np.float32)
def hear(i):
    t=time.perf_counter(); s,_=m.transcribe(pcm(i),language="fr",beam_size=1,condition_on_previous_text=False); x=" ".join(a.text.strip() for a in s); return time.perf_counter()-t,x
hear(0)
for i,r in enumerate(ref):
    d,x=hear(i); ts.append(d); w=wave.open(str(H/f"{i}.wav")); print(f"{d*1000:4.0f} ms  ({w.getnframes()/w.getframerate():.1f}s audio)  {r}  ->  {x}")
print(f"speech median {st.median(ts)*1000:.0f} ms")
