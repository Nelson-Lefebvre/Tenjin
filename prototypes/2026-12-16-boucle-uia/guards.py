"""THROWAWAY SPIKE. Tests of guards 2 (screen ready) and 3 (element identity), no model involved."""
import json, pathlib, statistics, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.stdout.reconfigure(encoding="utf-8")
from app import start
from mcp import Cua
from tenjin_spike import Desk, key
cua = Cua(sys.argv[1]); state = pathlib.Path(__file__).resolve().parent / "state.json"

def open_app(*extra):
    p = start(state, *extra)
    while True:
        w = next((w["window_id"] for w in cua.call("list_windows", pid=p.pid)["data"].get("windows", []) if w["title"] == "Courrier de test"), None)
        if w: return p, Desk(cua, p.pid, w)
        time.sleep(.1)
find = lambda els, i: next(e for e in els if e.get("automation_id") == i)

p, d = open_app()
els, _, _ = d.settle()
cua.call("click", pid=p.pid, window_id=d.wid, element_token=find(els, "save")["element_token"])
t = time.perf_counter(); els, texts, stable = d.settle(); early = time.perf_counter() - t
saved = json.loads(state.read_text(encoding="utf-8-sig"))["saved"]
print(f"2. stable={stable} after {early:.2f}s, status={texts[-1]!r}, really saved={saved is not None}")
while "Brouillon enregistré" not in d.observe()[1]: pass
print(f"2. waiting for the expected result instead: {time.perf_counter() - t:.2f}s, really saved={json.loads(state.read_text(encoding='utf-8-sig'))['saved'] is not None}")
p.kill()

p, d = open_app("-Shift")
old, _ = d.observe(); target = find(old, "del"); row = target["element_index"]
while len(new := d.observe()[0]) == len(old): time.sleep(.2)
by_row = next(e for e in new if e["element_index"] == row); by_key = next(e for e in new if key(e) == key(target))
print(f"3. decided on row {row} {target['label']!r}; same row now is {by_row['label']!r}; by identity {by_key['label']!r}")
r = cua.call("click", pid=p.pid, window_id=d.wid, element_token=target["element_token"])
print(f"3. old token: error={r['error']} {r['data'].get('code')}")
p.kill()
print(f"tree read median {statistics.median(d.read_ms):.0f} ms over {len(d.read_ms)}"); cua.close()
