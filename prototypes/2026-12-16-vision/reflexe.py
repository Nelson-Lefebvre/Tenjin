"""See a red square, click it. No model. Compares a teleported click, a glided click and a click that never moves the pointer."""
import sys,time,subprocess,ctypes,threading,numpy as np,cv2
from ctypes import wintypes as W
from windows_capture import WindowsCapture
u=ctypes.windll.user32; ctypes.windll.shcore.SetProcessDpiAwareness(2)
u.WindowFromPoint.argtypes=[W.POINT]; u.WindowFromPoint.restype=W.HWND; u.GetAncestor.restype=W.HWND; u.GetAncestor.argtypes=[W.HWND,W.UINT]; u.FindWindowW.restype=W.HWND; u.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM]; u.ScreenToClient.argtypes=[W.HWND,ctypes.POINTER(W.POINT)]; u.ClientToScreen.argtypes=u.ScreenToClient.argtypes; u.ChildWindowFromPoint.restype=W.HWND
class MI(ctypes.Structure): _fields_=[("dx",W.LONG),("dy",W.LONG),("d",W.DWORD),("f",W.DWORD),("t",W.DWORD),("e",ctypes.c_size_t)]
class IN(ctypes.Structure): _fields_=[("type",W.DWORD),("mi",MI)]
vx,vy,vw,vh=[u.GetSystemMetrics(i) for i in(76,77,78,79)]
def send(x,y,*fl):
    a=[IN(0,MI(round((x-vx)*65536/vw+.5),round((y-vy)*65536/vh+.5),0,f|0xC001,0,0x7E17)) for f in fl]; u.SendInput(len(a),(IN*len(a))(*a),ctypes.sizeof(IN))
def pos(): p=W.POINT(); u.GetCursorPos(ctypes.byref(p)); return p.x,p.y
def run(mode,sec=6):
    p=subprocess.Popen([sys.executable,str(__import__("pathlib").Path(__file__).with_name("cible.py")),str(sec)],stdout=subprocess.PIPE,text=True); h=None
    while not h: time.sleep(.05); h=u.FindWindowW(None,"tenjin-cible")
    home=pos(); st=dict(last=None,mine=None,stop=False,det=[],act=[],n=0,t=0.)
    cap=WindowsCapture(cursor_capture=False,draw_border=None,window_name="tenjin-cible")
    @cap.event
    def on_frame_arrived(f,ctl):
        if st["stop"] or p.poll() is not None: ctl.stop(); return
        st["n"]+=1; t=time.perf_counter(); b=f.frame_buffer; m=(b[...,2]>230)&(b[...,1]<90)&(b[...,0]<80); ys,xs=np.where(m[::4,::4]); st["det"].append((time.perf_counter()-t)*1000)
        if len(xs)<20: return
        w=W.RECT(); ctypes.windll.dwmapi.DwmGetWindowAttribute(W.HWND(h),9,ctypes.byref(w),16); x,y=w.left+int(xs.mean()*4)+1,w.top+int(ys.mean()*4)+1
        if (x,y)==st["last"] and time.perf_counter()-st["t"]<.25: return
        if u.GetAncestor(u.WindowFromPoint(W.POINT(x,y)),2)!=h: return             # never click outside the test window
        if mode!="message" and st["mine"] and max(abs(a-b) for a,b in zip(pos(),st["mine"]))>3: st["stop"]=True; print("pointer not where I left it: stopped", pos(), st["mine"]); return
        st["last"]=(x,y); t=time.perf_counter()
        if mode=="teleport": send(x,y,1,2,4); st["mine"]=(x,y)
        elif mode=="glide":
            a=pos()
            for k in range(1,16): e=k/15; e=e*e*(3-2*e); send(round(a[0]+(x-a[0])*e),round(a[1]+(y-a[1])*e),1); time.sleep(.0155)
            send(x,y,1,2,4); st["mine"]=(x,y)
        else:
            t2=u.WindowFromPoint(W.POINT(x,y)); q=W.POINT(x,y); u.ScreenToClient(t2,ctypes.byref(q)); lp=(q.y<<16)|q.x
            for msg,wp in((0x200,0),(0x201,1),(0x202,0)): u.PostMessageW(t2,msg,wp,lp)
        st["t"]=time.perf_counter(); st["act"].append((st["t"]-t)*1000)
    @cap.event
    def on_closed(): pass
    ctl=cap.start_free_threaded(); out=p.communicate()[0].strip(); st["stop"]=True
    try: ctl.stop()
    except Exception: pass
    if mode!="message" and st["mine"]==pos(): send(*home,1)
    print(f"{mode:9} {out}  frames/s {st['n']/sec:.0f}  detect {np.median(st['det']):.2f} ms  act {np.median(st['act']) if st['act'] else 0:.2f} ms  pointer back/unmoved {max(abs(a-b) for a,b in zip(pos(),home))<=2}",flush=True)
for m in sys.argv[1:] or ("teleport","message","glide"): run(m); time.sleep(.5)
