"""Read-only, counts only. How often do two actionable elements share one identity?"""
import sys,collections,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"2026-12-16-boucle-uia")); sys.stdout.reconfigure(encoding="utf-8")
from mcp import Cua
c=Cua(sys.argv[1]); A={"Button","Edit","Hyperlink","MenuItem","TabItem","ListItem","CheckBox","ComboBox","TreeItem","RadioButton"}
try:
    for w in c.call("list_windows")["data"]["windows"]:
        if w["app_name"].lower() not in("explorer.exe","chrome.exe") or not w["title"]: continue
        E=c.call("get_window_state",pid=w["pid"],window_id=w["window_id"],include_screenshot=False,tree_format="elements")["data"]["elements"]
        if len(E)<30: continue
        print(w["app_name"],len(E),"fields:",sorted({k for e in E for k in e}))
        byi={e["element_index"]:e for e in E}
        def up(e):
            for k in("parent_index","parent","parent_element_index"):
                if e.get(k) in byi: return byi[e[k]]
        def path(e,n=3):
            o=[]
            while n and (e:=up(e)): o.append((e["role"],e.get("automation_id"),e.get("label"))); n-=1
            return tuple(o)
        K={"id or label (current)":lambda e:(e["role"],e.get("automation_id") or e.get("label")),"id + label":lambda e:(e["role"],e.get("automation_id"),e.get("label")),"id + label + 3 ancestors":lambda e:(e["role"],e.get("automation_id"),e.get("label"),path(e))}
        X=[e for e in E if e["role"] in A]
        for n,f in K.items():
            q=collections.Counter(map(f,X)); print(f"   {n:26} ambiguous {sum(v for v in q.values() if v>1)/len(X):4.0%} of {len(X)}")
finally: c.close()
