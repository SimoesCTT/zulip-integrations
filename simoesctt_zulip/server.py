"""Stdlib HTTP server wiring the six integrations to Zulip.

Outgoing webhooks (interactive, Zulip POSTs to us, we reply in-band):
    POST /outgoing/ferrilint    @**ferrilint** audit <spec>
    POST /outgoing/tesseract    @**tesseract** analyze <sql>
    POST /outgoing/unic         @**unic** check <code>   (run off by default)
  Zulip payload: {"data": "...", "token": "...", "message": {...}, ...}
  Reply: {"content": "..."} or {"response_not_required": true}
  If OUTGOING_TOKEN_<NAME> is set, the payload token must match it
  (constant-time compare); set it — it is in the bot's zuliprc.

Incoming alert webhooks (agents POST to us, we post into Zulip):
    POST /incoming/riemann      {"metric": "...", "value": 812.5}
    POST /incoming/watchtower   {"host": "web-1", "disk_used_percent": 93.2, ...}
    POST /incoming/constantine  {"robot_id": "arm-01", "state": "fault", ...}
  Header X-SimoesCTT-Secret must match INCOMING_SECRET; the endpoints are
  disabled (503) until it is set. Alerts are delivered via the Zulip REST
  API when ZULIP_SITE, ZULIP_BOT_EMAIL, ZULIP_BOT_API_KEY, ZULIP_CHANNEL
  and ZULIP_TOPIC are set; otherwise the formatted message is returned in
  the JSON response (dry-run) and nothing is posted.

Run:  python3 -m simoesctt_zulip.server   (PORT env, default 8080)
Constantine is read-only: there is no endpoint that commands a robot.
"""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import alerts, client, handlers

MAX_BODY_BYTES = 16 * 1024
OUTGOING = {"ferrilint": handlers.ferrilint_reply,
            "tesseract": handlers.tesseract_reply,
            "unic": handlers.unic_reply}


def make_handler(env=None, riemann_state=None, sender=None):
    env = os.environ if env is None else env
    state = riemann_state or alerts.RiemannState(env.get("RIEMANN_STATE_FILE", ""))
    sender = sender or client.send_channel_message

    class Handler(BaseHTTPRequestHandler):
        server_version = "SimoesCTT-Zulip/0.1"

        def log_message(self, fmt, *args):  # never log secrets/bodies
            pass

        def _send_json(self, status, obj):
            body = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY_BYTES:
                raise ValueError("body too large (16 KiB cap)")
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8"))

        def do_GET(self):
            if self.path.rstrip("/") in ("", "/healthz"):
                self._send_json(200, {"ok": True, "service": "simoesctt-zulip",
                                      "outgoing": sorted(OUTGOING),
                                      "incoming": ["constantine", "riemann",
                                                   "watchtower"]})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            parts = [p for p in self.path.split("?")[0].split("/") if p]
            try:
                if len(parts) == 2 and parts[0] == "outgoing" and parts[1] in OUTGOING:
                    self._outgoing(parts[1])
                elif len(parts) == 2 and parts[0] == "incoming":
                    self._incoming(parts[1])
                else:
                    self._send_json(404, {"error": "not found"})
            except (ValueError, KeyError, TypeError) as exc:
                self._send_json(400, {"error": str(exc)})

        def _outgoing(self, name):
            payload = self._read_json()
            expected = env.get(f"OUTGOING_TOKEN_{name.upper()}", "")
            if expected and not hmac.compare_digest(
                    str(payload.get("token", "")), expected):
                self._send_json(403, {"error": "bad webhook token"})
                return
            data = payload.get("data")
            if not isinstance(data, str):
                data = (payload.get("message") or {}).get("content", "")
            content = OUTGOING[name](data or "")
            if not content:
                self._send_json(200, {"response_not_required": True})
            else:
                self._send_json(200, {"content": content})

        def _incoming(self, name):
            secret = env.get("INCOMING_SECRET", "")
            if not secret:
                self._send_json(503, {"error": "incoming webhooks disabled: "
                                               "INCOMING_SECRET is not set"})
                return
            given = self.headers.get("X-SimoesCTT-Secret", "")
            if not hmac.compare_digest(given, secret):
                self._send_json(403, {"error": "bad secret"})
                return
            payload = self._read_json()
            if name == "riemann":
                content, detail = alerts.riemann_alert(payload, state, env)
            elif name == "watchtower":
                content, detail = alerts.watchtower_alert(payload, env)
            elif name == "constantine":
                content, detail = alerts.constantine_alert(payload, env)
            else:
                self._send_json(404, {"error": "not found"})
                return
            if content is None:
                self._send_json(200, {"posted": False, **detail})
                return
            site, email = env.get("ZULIP_SITE", ""), env.get("ZULIP_BOT_EMAIL", "")
            key, channel = env.get("ZULIP_BOT_API_KEY", ""), env.get("ZULIP_CHANNEL", "")
            topic = env.get("ZULIP_TOPIC", name)
            if site and email and key and channel:
                result = sender(site, email, key, channel, topic, content)
                self._send_json(200, {"posted": True, "zulip": result, **detail})
            else:  # dry-run: formatted but not delivered anywhere
                self._send_json(200, {"posted": False, "dry_run": True,
                                      "content": content, **detail})

    return Handler


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), make_handler())
    print(f"simoesctt-zulip listening on :{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
