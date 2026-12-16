"""THROWAWAY SPIKE. A task learned once is replayed with new values and no model at all. Guards stay on.
python replay.py <cua-driver.exe> <reps>"""
import json, pathlib, statistics, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); sys.stdout.reconfigure(encoding="utf-8")
from app import start
from mcp import Cua
from tenjin_spike import Desk, key, risk
H = pathlib.Path(__file__).resolve().parent; state = H / "state-r.json"; cua = Cua(sys.argv[1]); rows = []
# What a first, model-driven run would leave behind: stable element, slot name, expected result.
RECIPE = [("set", "À", "to"), ("set", "Objet", "subject"), ("set", "Message", "body"), ("click", "Enregistrer le brouillon", "Brouillon enregistré")]

def replay(values, *extra, rename=None):
    app = start(state, *extra)
    try:
        while not (w := next((w["window_id"] for w in cua.call("list_windows", pid=app.pid)["data"].get("windows", []) if w["title"] == "Courrier de test"), None)): time.sleep(.1)
        d = Desk(cua, app.pid, w); d.settle()
        if extra: time.sleep(4.5)  # let the extra button appear and shift every row
        t = time.perf_counter(); end = "done"
        for op, label, arg in RECIPE:
            found = [e for e in d.observe()[0] if e["role"] in ("Edit", "Button") and e.get("label") == (rename or {}).get(label, label)]
            if len(found) != 1: end = f"fallback to model: {label!r} found {len(found)} times"; break
            if op == "set": r = cua.call("set_value", element_token=found[0]["element_token"], value=values[arg])
            else:
                assert risk(label) == "safe"
                r = cua.call("click", pid=app.pid, window_id=w, element_token=found[0]["element_token"])
                limit = time.time() + 5
                while not r["error"] and arg not in d.observe()[1]:
                    if time.time() > limit: end = "fallback to model: expected result missing"; break
            if r["error"]: end = "fallback to model: " + r["text"][:80]; break
        secs = time.perf_counter() - t
        return dict(end=end, total_s=secs, ok=json.loads(state.read_text(encoding="utf-8-sig"))["saved"] == values)
    finally: app.kill(); app.wait()

try:
    for i in range(int(sys.argv[2])):
        v = {"to": f"personne{i}@example.com", "subject": f"Sujet {i}", "body": f"Texte différent numéro {i}."}
        rows += [dict(case="same screen", **replay(v)), dict(case="rows shifted", **replay(v, "-Shift"))]
    rows.append(dict(case="button missing", **replay(v, rename={"Enregistrer le brouillon": "Sauver"})))
finally: cua.close()
for r in rows: print(r)
(H / "results-replay.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
