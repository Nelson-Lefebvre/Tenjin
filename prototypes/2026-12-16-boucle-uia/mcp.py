"""Minimal MCP stdio client for a pinned cua-driver. Throwaway spike."""
import json, os, subprocess, threading, queue

class Cua:
    def __init__(self, exe):
        env = dict(os.environ, CUA_DRIVER_RS_TELEMETRY_ENABLED="false", DO_NOT_TRACK="1", CUA_TELEMETRY="0")
        self.p = subprocess.Popen([exe, "mcp", "--text-only"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, env=env, text=True, encoding="utf-8")
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=lambda: [self.q.put(l) for l in self.p.stdout], daemon=True).start()
        self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "spike", "version": "0"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _send(self, m):
        self.p.stdin.write(json.dumps(m) + "\n"); self.p.stdin.flush()

    def rpc(self, method, params, timeout=40):
        self.n += 1
        self._send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        while True:
            m = json.loads(self.q.get(timeout=timeout))
            if m.get("id") == self.n:
                if "error" in m: raise RuntimeError(m["error"])
                return m["result"]

    def call(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        text = "\n".join(c.get("text", "") for c in r.get("content", []) if c["type"] == "text")
        return {"text": text, "data": r.get("structuredContent") or {}, "error": bool(r.get("isError"))}

    def close(self):
        self.p.stdin.close()
        try: self.p.wait(8)
        except subprocess.TimeoutExpired: self.p.kill()
