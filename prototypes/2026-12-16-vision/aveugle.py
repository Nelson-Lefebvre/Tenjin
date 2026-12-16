"""THROWAWAY SPIKE. Blind window (one canvas, accessibility off): find by picture or contours, click and type in the background."""
import sys,time,subprocess,pathlib,base64,ctypes,json,numpy as np,cv2
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"2026-12-16-boucle-uia")); sys.stdout.reconfigure(encoding="utf-8")
from mcp import Cua
H=pathlib.Path(__file__).resolve().parent; (H/"shots").mkdir(exist_ok=True); exe=sys.argv[1]; c=Cua(exe)
T={t["name"]:t for t in c.rpc("tools/list",{})["tools"]} if "--schema" in sys.argv else {}
for n in("click","type_text","get_window_state"): 
    if T: print(n,json.dumps(T[n]["inputSchema"]["properties"],ensure_ascii=False)[:1800])
fg=lambda:ctypes.windll.user32.GetForegroundWindow(); before=fg()
p=subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe",f"--user-data-dir={H/'shots'/('prof'+str(len(sys.argv)))}","--no-first-run","--no-default-browser-check","--disable-renderer-accessibility",*[a for a in sys.argv[2:] if a.startswith("--disable-")],"--window-size=920,680","--window-position=80,80","--app="+(H/"aveugle.html").as_uri()])
try:
    def win(): return next((w for w in c.call("list_windows")["data"]["windows"] if w["title"].startswith("aveugle")),None)
    while not (w:=win()): time.sleep(.3)
    time.sleep(2); "--visible" in sys.argv or ctypes.windll.user32.SetForegroundWindow(before); "--visible" in sys.argv and ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(w["window_id"]),ctypes.c_void_p(-1),0,0,0,0,0x13); time.sleep(1); print("target in front:",fg()==w["window_id"])
    a=dict(pid=w["pid"],window_id=w["window_id"]); s=c.call("get_window_state",**a,include_screenshot=False,tree_format="elements")["data"]; print("elements in tree:",len(s["elements"]),[e["role"] for e in s["elements"]][:8])
    shot=H/"shots"/"s.png"
    for k in range(5):
        c.call("get_window_state",**a,include_screenshot=True,tree_format="elements",screenshot_out_file=str(shot)); im=cv2.imread(str(shot)); hsv=np.abs(im.astype(int)-np.array([242,101,88])).sum(2)<40
        print(f"capture {k}: button pixels {int(hsv.sum())}"); 
        if hsv.sum()>1000: break
        time.sleep(1.5)
    if hsv.sum()<1000: im=None
    if im is not None:
        ys,xs=np.where(hsv); x,y=float(xs.mean()),float(ys.mean()); print("button found at",round(x),round(y))
        f=fg(); r=c.call("click",**a,x=x,y=y); time.sleep(.6); print("click:",r["error"],str(r["data"])[:260] or r["text"][:260]); print("title now:",win()["title"],"| focus kept:",fg()==f)
        r=c.call("type_text",**a,text="bonjour"); time.sleep(.8); print("type:",r["error"],str(r["data"])[:260] or r["text"][:200]); print("title now:",win()["title"],"| focus kept:",fg()==f)
        if r["error"]:
            t0=time.perf_counter(); r=c.call("type_text",**a,text="bonjour",delivery_mode="foreground"); ms=(time.perf_counter()-t0)*1000; time.sleep(.8); print(f"type, foreground: {ms:.0f} ms",r["error"],str(r["data"])[:160]); print("title now:",win()["title"],"| focus given back:",fg()==f)
finally: c.close(); subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],capture_output=True)
