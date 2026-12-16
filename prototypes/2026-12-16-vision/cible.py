"""Test window: 16x16 grid, one square lights up at a time. Measures paint -> click, like the published reaction tests."""
import tkinter as tk,random,time,ctypes,sys,json
ctypes.windll.shcore.SetProcessDpiAwareness(2); N,S=16,40
r=tk.Tk(); r.title("tenjin-cible"); r.geometry(f"{N*S}x{N*S}+200+120"); r.resizable(0,0); r.attributes("-topmost",1)
c=tk.Canvas(r,width=N*S,height=N*S,bg="#202225",highlightthickness=0); c.pack(); q=c.create_rectangle(0,0,0,0,fill="#ff3b30",outline=""); T=[]; miss=[0]; cur=[0,0,0.]
def new():
    while True:
        a,b=random.randrange(N),random.randrange(N)
        if [a,b]!=cur[:2]: break
    c.coords(q,a*S,b*S,a*S+S,b*S+S); r.update_idletasks(); cur[:]=[a,b,time.perf_counter()]
def hit(e):
    if [e.x//S,e.y//S]==cur[:2]: T.append((time.perf_counter()-cur[2])*1000); new()
    else: miss[0]+=1
c.bind("<Button-1>",hit); new()
def end(): T.sort(); n=len(T); print(json.dumps({"hits":n,"missed":miss[0],"median_ms":round(T[n//2],1) if n else None,"p90_ms":round(T[int(n*.9)],1) if n else None})); r.destroy()
r.after(int(float(sys.argv[1])*1000),end); r.mainloop()
