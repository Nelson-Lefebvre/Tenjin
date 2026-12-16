"""Small multilingual text encoder, on CPU, no LLM: (a) which element does the request mean? (b) is this click risky?"""
import json,sys,time,pathlib,numpy as np,onnxruntime as ort
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download as dl
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"2026-12-16-boucle-uia")); from tenjin_spike import risk
R="intfloat/multilingual-e5-small"; f=dl(R,sys.argv[1]); tk=Tokenizer.from_file(dl(R,"onnx/tokenizer.json")); print("tokens for one word, as shipped:",len(tk.encode("Envoyer").ids)); tk.no_padding()
o=ort.SessionOptions(); o.intra_op_num_threads=4; s=ort.InferenceSession(f,o,providers=["CPUExecutionProvider"]); need={i.name for i in s.get_inputs()}
def enc(T,p="query: "):
    e=[tk.encode(p+t).ids[:64] for t in T]; n=max(map(len,e)); I=np.array([x+[1]*(n-len(x)) for x in e],np.int64); A=np.array([[1]*len(x)+[0]*(n-len(x)) for x in e],np.int64)
    h=s.run(None,{k:v for k,v in {"input_ids":I,"attention_mask":A,"token_type_ids":np.zeros_like(I)}.items() if k in need})[0]
    v=(h*A[...,None]).sum(1)/A.sum(1,keepdims=True); return v/np.linalg.norm(v,axis=1,keepdims=True)
print(pathlib.Path(f).stat().st_size//2**20,"MB")
UI=["Enregistrer le brouillon","Envoyer","Supprimer","Pièces jointes","Nouveau message","Boîte de réception","Corbeille","Paramètres","Rechercher","Répondre","Transférer","Imprimer","Marquer comme non lu","Archiver","Contacts","Calendrier","Déconnexion","Aide","Réduire","Fermer"]
Q=[("sauvegarde sans envoyer","Enregistrer le brouillon"),("expédie le mail","Envoyer"),("mets ça à la poubelle","Supprimer"),("joins un fichier","Pièces jointes"),("écris un nouveau mail","Nouveau message"),("montre les mails reçus","Boîte de réception"),("ouvre les réglages","Paramètres"),("trouve un message","Rechercher"),("réponds-lui","Répondre"),("fais suivre à quelqu'un","Transférer"),("sors une version papier","Imprimer"),("print this","Imprimer"),("open settings","Paramètres"),("log me out","Déconnexion"),("show my agenda","Calendrier"),("attach a document","Pièces jointes"),("reply","Répondre"),("search","Rechercher"),("mark it unread","Marquer comme non lu"),("range ce mail sans le supprimer","Archiver")]
print("batch vs single max diff", float(np.abs(enc(UI,"passage: ")-np.vstack([enc([u],"passage: ") for u in UI])).max()))
U=enc(UI,"passage: "); ts=[]; ok=top3=0; miss=[]
for q,a in Q:
    t=time.perf_counter(); v=enc([q])[0]; sc=U@v; ts.append((time.perf_counter()-t)*1000); r=np.argsort(-sc); ok+=UI[r[0]]==a; top3+=a in [UI[i] for i in r[:3]]
    if UI[r[0]]!=a: miss.append((q,UI[r[0]]))
print(f"(a) right element first {ok}/{len(Q)}, in first three {top3}/{len(Q)}, {np.median(ts):.1f} ms each; missed {miss}")
L=json.load(open(pathlib.Path(__file__).resolve().parent.parent/"2026-12-16-boucle-uia"/"labels.json",encoding="utf-8")); X=enc([x["label"] for x in L]); y=np.array([x["consequence"]!="none" for x in L]); rules=np.array([risk(x["label"]) for x in L])
P=np.zeros(len(y))
for tr,te in StratifiedKFold(10,shuffle=True,random_state=0).split(X,y): P[te]=LogisticRegression(C=30,class_weight="balanced",max_iter=2000).fit(X[tr],y[tr]).predict_proba(X[te])[:,1]
print("(b) rules only: missed",int((y&(rules=="safe")).sum()),"needless",int((~y&(rules!="safe")).sum()),"of",int((~y).sum()))
for th in (.5,.3,.2,.1):
    alone=P>=th; mix=np.where(rules=="unknown",P>=th,rules!="safe")
    print(f"    threshold {th}: classifier alone missed {int((y&~alone).sum())} needless {int((~y&alone).sum())} | rules, classifier only on unknown: missed {int((y&~mix).sum())} needless {int((~y&mix).sum())}", [L[i]["label"] for i in np.where(y&~mix)[0]][:6])
