"""WhatsApp Cloud API adapter (text and taps). Off until the four settings below exist.

Voice notes on WhatsApp need a speech service (e.g. Bhashini) that is NOT connected yet;
people who send one are asked to type instead.
"""
import hashlib
import hmac
import json
import logging
import os
import urllib.request
from collections import deque

from . import bot

log = logging.getLogger("anubhav")
_seen = deque(maxlen=2000)  # Meta re-sends messages it thinks were missed
cfg = lambda k: os.environ.get(k, "")
KEYS = ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN")


def ready():
    return all(cfg(k) for k in KEYS)


def signed(body, header):
    want = "sha256=" + hmac.new(cfg("WHATSAPP_APP_SECRET").encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(want, header or "")


def founder_id(phone):
    """The phone number itself is never stored."""
    return "wa_" + hmac.new(cfg("WHATSAPP_APP_SECRET").encode(), phone.encode(), hashlib.sha256).hexdigest()[:32]


def send(payload):
    url = f"https://graph.facebook.com/{cfg('WHATSAPP_API_VERSION') or 'v21.0'}/{cfg('WHATSAPP_PHONE_ID')}/messages"
    req = urllib.request.Request(url, json.dumps({"messaging_product": "whatsapp", **payload}).encode(),
                                 {"Authorization": f"Bearer {cfg('WHATSAPP_TOKEN')}", "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=15).close()
    except OSError as e:
        log.warning("WhatsApp send failed: %s", e)


def payloads(phone, messages, link):
    """Bot messages -> WhatsApp payloads."""
    for m in messages:
        text = m["text"]
        if m.get("why"):
            text += "\n\n" + "\n".join(f"_{w}_" for w in m["why"])
        for l in m.get("links", []):
            text += f"\n{l['label']}: {link(l['url'])}"
        yield {"to": phone, "type": "text", "text": {"body": text[:4000]}}
        if m.get("chips"):
            yield {"to": phone, "type": "interactive", "interactive": {
                "type": "list", "body": {"text": "👇"}, "action": {"button": "Choose / தேர்வு", "sections": [{"title": "Anubhav", "rows": [
                    {"id": c["send"][:200], "title": c["label"][:24]} for c in m["chips"][:10]]}]}}}


def receive(data, link):
    for entry in data.get("entry", []):
        for ch in entry.get("changes", []):
            for msg in ch.get("value", {}).get("messages", []):
                if msg.get("id") in _seen:
                    continue
                _seen.append(msg.get("id"))
                phone, kind = msg["from"], msg.get("type")
                if kind == "text":
                    said = msg["text"]["body"]
                elif kind == "interactive":
                    said = msg["interactive"].get("list_reply", {}).get("id", "")
                else:
                    send({"to": phone, "type": "text", "text": {"body": "Please type your message for now.\nஇப்போதைக்கு எழுதி அனுப்புங்கள்."}})
                    continue
                fid = founder_id(phone)
                for p in payloads(phone, bot.reply(fid, said, wait=True), lambda u: link(u, fid)):
                    send(p)
