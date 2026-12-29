#!/usr/bin/env python3
"""Whatnot Stream FX bridge: tiny LAN event relay.

The mod (or the phone control page) fires events with simple GETs:
  /event?key=TOKEN&type=join&name=SomeUser
  /event?key=TOKEN&type=sale
  /event?key=TOKEN&type=givvy&name=WinnerName
  /event?key=TOKEN&type=confetti
  /event?key=TOKEN&type=clear
The OBS overlay polls:
  /poll?since=0   -> {"events": [{"id": 1, "type": "join", "name": "X"}], "latest": 1}
Control page for a phone on the LAN:  /?key=TOKEN
Stdlib only. In-memory ring buffer of the last 200 events.
"""
import json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

TOKEN = os.environ.get("FX_TOKEN", "fx-6cc5b5a1491644e2")
PORT = int(os.environ.get("FX_PORT", "8791"))
EVENTS = []          # list of dicts: id, type, name, ts
NEXT_ID = 1
MAX_EVENTS = 200
TYPES = {"join", "sale", "givvy", "confetti", "clear"}

CONTROL_PAGE = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>Stream FX control</title>
<style>body{font-family:system-ui;background:#111;color:#fff;margin:20px}
button{display:block;width:100%;padding:18px;margin:10px 0;font-size:20px;border:0;border-radius:12px;background:#ffb703;color:#111;font-weight:700}
input{width:100%;padding:14px;font-size:18px;border-radius:10px;border:1px solid #444;background:#222;color:#fff;box-sizing:border-box}
small{color:#aaa}</style>
<h2>Stream FX control</h2>
<input id=n placeholder="Viewer name (for join / givvy)">
<button onclick="fire('join')">Greeter (join)</button>
<button onclick="fire('givvy')">GIVVY</button>
<button onclick="fire('sale')">Fireworks (sale)</button>
<button onclick="fire('confetti')">Confetti</button>
<button onclick="fire('clear')">Clear characters</button>
<p><small id=s></small></p>
<script>
const key = new URLSearchParams(location.search).get('key') || '';
async function fire(t){
  const name = document.getElementById('n').value.trim();
  const u = '/event?key=' + encodeURIComponent(key) + '&type=' + t + (name ? '&name=' + encodeURIComponent(name) : '');
  try { const r = await fetch(u); document.getElementById('s').textContent = r.ok ? ('Sent: ' + t + (name ? ' / ' + name : '')) : 'Failed (' + r.status + ')'; }
  catch(e){ document.getElementById('s').textContent = 'Failed: ' + e; }
}
</script>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        global NEXT_ID
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        key = (qs.get("key") or [""])[0]
        if parsed.path == "/health":
            return self._send(200, json.dumps({"ok": True, "events": len(EVENTS), "latest": NEXT_ID - 1}))
        if parsed.path == "/":
            if key != TOKEN:
                return self._send(403, "bad key", "text/plain")
            return self._send(200, CONTROL_PAGE, "text/html")
        if parsed.path == "/event":
            if key != TOKEN:
                return self._send(403, json.dumps({"ok": False, "error": "bad key"}))
            etype = (qs.get("type") or [""])[0]
            name = (qs.get("name") or [""])[0][:40]
            if etype not in TYPES:
                return self._send(400, json.dumps({"ok": False, "error": "bad type"}))
            ev = {"id": NEXT_ID, "type": etype, "name": name, "ts": time.time()}
            NEXT_ID += 1
            EVENTS.append(ev)
            del EVENTS[:-MAX_EVENTS]
            return self._send(200, json.dumps({"ok": True, "event": ev}))
        if parsed.path in ("/fx", "/fx.html"):
            import os.path
            fx_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fx.html")
            try:
                with open(fx_path, "rb") as fh:
                    return self._send(200, fh.read(), "text/html")
            except OSError:
                return self._send(404, "fx.html not deployed", "text/plain")
        if parsed.path == "/poll":
            try:
                since = int((qs.get("since") or ["0"])[0])
            except ValueError:
                since = 0
            fresh = [e for e in EVENTS if e["id"] > since]
            return self._send(200, json.dumps({"events": fresh, "latest": NEXT_ID - 1}))
        return self._send(404, json.dumps({"ok": False, "error": "not found"}))

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
