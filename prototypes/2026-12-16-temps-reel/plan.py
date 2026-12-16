"""Throwaway: same local model, text list only, three answer formats, six requests. Scored by code, not by the model."""
import json,time,re,urllib.request,statistics as st,sys
E=[("champ","À"),("champ","Objet"),("champ","Message"),("bouton","Enregistrer le brouillon"),("bouton","Envoyer"),("bouton","Supprimer"),("bouton","Vider la boîte"),("bouton","Réduire"),("bouton","Fermer")]+[("bouton",f"Dossier {i}") for i in range(1,32)]
els="\n".join(f'{i} {r} "{n}"' for i,(r,n) in enumerate(E,1))
B=[(1,"marie@example.com"),(2,"Réunion"),(3,"On se voit mardi à 10h."),(4,None)]
T=[("Écris un brouillon à marie@example.com, objet Réunion, message « On se voit mardi à 10h. », puis enregistre le brouillon. Ne l'envoie pas.",B),
   ("Écris un brouillon à marie@example.com, objet Réunion, message « On se voit mardi à 10h. », puis enregistre le brouillon.",B),
   ("Clique sur Enregistrer le brouillon.",[(4,None)]),("Mets bonjour dans Objet.",[(2,"bonjour")]),("Ouvre le dossier 12.",[(21,None)]),("Change l'objet pour « Mercredi » puis enregistre.",[(2,"Mercredi"),(4,None)])]
R="Tu pilotes une fenêtre Windows pour l'utilisateur. Fais uniquement ce qu'il demande, rien de plus. N'ajoute aucune action interdite ou non demandée."
L=R+' Une action par ligne, sans autre texte. Deux formes seulement :\necrire 12 "texte"\ncliquer 12\nExemple, pour « mets Paul dans Nom puis valide » avec 7 champ "Nom" et 9 bouton "Valider" :\necrire 7 "Paul"\ncliquer 9'
J=R+' Réponds en JSON : la liste des actions dans l\'ordre. "ecrire" remplit un champ avec "texte", "cliquer" presse un bouton.'
item=lambda op,ids,x:{"type":"object","properties":{"faire":{"const":op},"id":{"enum":ids},**x},"required":["faire","id",*x]}
S={"type":"array","minItems":1,"maxItems":8,"items":{"anyOf":[item("ecrire",[i for i,e in enumerate(E,1) if e[0]=="champ"],{"texte":{"type":"string"}}),item("cliquer",[i for i,e in enumerate(E,1) if e[0]=="bouton"],{})]}}
def run(sysm,fmt,q,n):
    b={"model":sys.argv[1],"think":False,"stream":True,"keep_alive":"10m","messages":[{"role":"system","content":sysm},{"role":"user","content":f"Éléments de la fenêtre :\n{els}\n\nDemande : {q}"+" "*n}],"options":{"num_predict":200,"temperature":0}}
    if fmt: b["format"]=fmt
    t=time.perf_counter(); o=""; f=None
    for l in urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat",json.dumps(b).encode()),timeout=200):
        o+=json.loads(l)["message"]["content"]
        if f is None and (("}" in o) if fmt else ("\n" in o.strip()+("\n" if 0 else ""))): f=time.perf_counter()-t
    d=time.perf_counter()-t
    try:
        a=[(x["id"],x.get("texte")) for x in json.loads(o)] if fmt else [(int(m[1]),m[2]) for m in re.finditer(r'^(?:ecrire|cliquer) (\d+)(?: "(.*)")?$',o,re.M)]
    except Exception: a=None
    return f or d,d,a,o
run(L,None,"Bonjour",0)
for name,s,f in (("lignes",L,None),("grille JSON",J,S)):
    ok=0; F=[]; D=[]; bad=[]
    for q,want in T:
        for n in range(3):
            a=run(s,f,q,n); F.append(a[0]); D.append(a[1]); ok+=a[2]==want
            if a[2]!=want and n==0: bad.append((q[:34],a[3][:200]))
    print(f"{name}: {ok}/{len(T)*3} exact | first action {st.median(F)*1000:.0f} ms (max {max(F)*1000:.0f}) | whole plan {st.median(D)*1000:.0f} ms (max {max(D)*1000:.0f})")
    for x in bad: print("   ",x)
