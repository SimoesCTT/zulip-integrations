"""Minimal Zulip REST client (stdlib only) for alert delivery.

Sends channel messages as an incoming-webhook/generic bot user via
POST {site}/api/v1/messages with HTTP Basic auth (bot email + API key),
per the Zulip send-message API. Credentials come from the environment
of the operator's own deployment; nothing is hard-coded or logged.
"""
import base64
import json
import urllib.parse
import urllib.request


def send_channel_message(site: str, bot_email: str, api_key: str,
                         channel: str, topic: str, content: str,
                         timeout: float = 10.0) -> dict:
    url = site.rstrip("/") + "/api/v1/messages"
    data = urllib.parse.urlencode({
        "type": "stream", "to": channel, "topic": topic[:60],
        "content": content}).encode()
    auth = base64.b64encode(f"{bot_email}:{api_key}".encode()).decode()
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))
