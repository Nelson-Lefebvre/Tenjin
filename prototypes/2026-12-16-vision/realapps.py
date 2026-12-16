"""Read-only. Counts only: no label, title or value is printed or stored."""
import sys,time,json,collections,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"2026-12-16-boucle-uia")); sys.stdout.reconfigure(encoding="utf-8")
from mcp import Cua
c=Cua(sys.argv[1])
try:
    ws=c.call("list_windows")["data"].get("windows",[])
    print("window fields:",sorted(ws[0]) if ws else None)
    seen=collections.Counter()
    for w in ws:
        app=(w.get("app_name") or w.get("process_name") or "?")
        if not w.get("title") or not any(k in app.lower() for k in ("explorer","chrome","discord","terminal","settings","steam","firefox","edge","applicationframe","armoury")): continue
        seen[app]+=1
        if seen[app]>2: continue
        for k in range(2):
            t=time.perf_counter(); r=c.call("get_window_state",pid=w["pid"],window_id=w["window_id"],include_screenshot=False,tree_format="elements"); ms=(time.perf_counter()-t)*1000
        if r["error"]: print(app,"ERROR",r["data"].get("code") if isinstance(r["data"],dict) else "", f"{ms:.0f} ms"); continue
        d=r["data"]; E=d["elements"]; roles=collections.Counter(e["role"] for e in E)
        act=[e for e in E if e["role"] in("Button","Edit","Hyperlink","MenuItem","TabItem","ListItem","CheckBox","ComboBox","TreeItem","RadioButton")]
        lab=sum(bool(e.get("label")) for e in act); ids=sum(bool(e.get("automation_id")) for e in act)
        keys=collections.Counter((e["role"],e.get("automation_id") or e.get("label","")) for e in act); amb=sum(n for n in keys.values() if n>1)
        print(f"{app:28} {ms:6.0f} ms  elements {len(E):5}  actionable {len(act):4}  labelled {lab/max(1,len(act)):4.0%}  with id {ids/max(1,len(act)):4.0%}  ambiguous identity {amb/max(1,len(act)):4.0%}  truncated {d.get('truncated')}", "minimized",w.get("minimized"),"on_screen",w.get("is_on_screen"))
finally: c.close()
