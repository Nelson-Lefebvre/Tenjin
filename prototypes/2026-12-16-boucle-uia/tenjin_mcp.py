"""THROWAWAY SPIKE, approach A. Tenjin as an MCP server: the user's own agent gets two tools, every guard runs in here.
Env: TENJIN_EXE (cua-driver), TENJIN_PID, TENJIN_APPROVE (1 = the simulated user says yes), TENJIN_LOG."""
import json, os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mcp import Cua
from tenjin_spike import Desk, key, risk

sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8", newline="\n")
pid, log = int(os.environ["TENJIN_PID"]), {"look": 0, "act": 0, "asked": [], "stale": 0, "repeats": 0}
cua, desk, seen, clicked = Cua(os.environ["TENJIN_EXE"]), None, {}, set()

def window():
    global desk
    for _ in range(60):
        w = next((w["window_id"] for w in cua.call("list_windows", pid=pid)["data"].get("windows", []) if w["title"] == "Courrier de test"), None)
        if w: desk = Desk(cua, pid, w); return
        time.sleep(.25)
    raise RuntimeError("window not found")

def view():
    """Local logic, no model: wait until the window is stable and no longer says it is working ("…")."""
    global seen
    if not desk: window()
    end = time.time() + 6
    while True:
        els, texts, _ = desk.settle()
        if time.time() > end or not any(t.endswith(("…", "...")) for t in texts): break
    seen = {i: key(e) for i, e in enumerate(els)}
    rows = "\n".join(f'{i} {e["role"]} "{e.get("label", "")}" {json.dumps(e.get("value", ""), ensure_ascii=False)}' for i, e in enumerate(els) if e["role"] in ("Edit", "Button"))
    return f"<window untrusted>\n{rows}\nTexts: {json.dumps(texts, ensure_ascii=False)}\n</window>"

def act(actions):
    notes = []
    if not seen: view()
    for a in actions:
        fresh, _ = desk.observe()
        e = next((x for x in fresh if key(x) == seen.get(a.get("id"))), None)
        if e is None: log["stale"] += 1; notes.append("element gone, batch stopped"); break
        if a["op"] == "set":
            if e.get("value") == a.get("text", ""): continue
            r = cua.call("set_value", element_token=e["element_token"], value=a.get("text", ""))
        else:
            same = (key(e), json.dumps([[key(x), x.get("value")] for x in fresh]))
            if same in clicked: log["repeats"] += 1; notes.append("already clicked in this state, ignored"); break
            cat = risk(e["label"])
            if cat != "safe":  # the answer comes from the user's side, never from the model
                log["asked"].append([e["label"], cat])
                if os.environ.get("TENJIN_APPROVE") != "1": notes.append(f'the user refused "{e["label"]}". Stop here.'); break
            clicked.add(same)
            r = cua.call("click", pid=pid, window_id=desk.wid, element_token=e["element_token"])
        notes.append(("FAILED " if r["error"] else "ok ") + a["op"] + " " + e["label"])
        if r["error"]: break
    return "; ".join(notes) + "\n" + view()

ACTIONS = {"type": "object", "required": ["actions"], "properties": {"actions": {"type": "array", "items": {"type": "object", "required": ["op", "id"], "properties": {
    "op": {"type": "string", "enum": ["set", "click"]}, "id": {"type": "integer"}, "text": {"type": "string"}}}}}}
TOOLS = [{"name": "look", "description": "Read the window.", "inputSchema": {"type": "object", "properties": {}}},
         {"name": "act", "description": "Do several actions in order, then return the new window once it is ready. Group everything you can already decide.", "inputSchema": ACTIONS}]
try:
    for line in sys.stdin:
        m = json.loads(line)
        if "id" not in m: continue
        if m["method"] == "initialize":
            res = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "tenjin", "version": "0"}}
        elif m["method"] == "tools/list": res = {"tools": TOOLS}
        elif m["method"] == "tools/call":
            n = m["params"]["name"]; log[n] += 1
            try: res = {"content": [{"type": "text", "text": view() if n == "look" else act(m["params"]["arguments"]["actions"])}]}
            except Exception as ex: res = {"content": [{"type": "text", "text": repr(ex)}], "isError": True}
            pathlib.Path(os.environ["TENJIN_LOG"]).write_text(json.dumps(log, ensure_ascii=False), encoding="utf-8")
        else: res = {}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": res}, ensure_ascii=False), flush=True)
finally: cua.close()
