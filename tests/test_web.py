import hashlib, hmac, json
import pytest
from anubhav import store, whatsapp

STORY = "I had a tiffin shop in Gugai. Rent was 4,000. Food was wasted. I closed after 5 months."
rec = lambda c, t=STORY: {k: v["value"] for k, v in c.post("/api/extract", json={"text": t}).json["record"].items()}
def join(c):
    for t in ("hi", "English", "tiffin", "Fairlands", "20000", "no", "yes", "skip"): r = c.post("/api/chat", json={"text": t})
    return r


def test_chat_and_history(client):
    assert join(client).json["lang"] == "en"
    assert len(client.get("/api/history").json["messages"]) > 10


def test_bad_input(client):
    assert client.post("/api/chat", data="text=hi").status_code == 400
    assert client.post("/api/chat", json={"text": "  "}).status_code == 400
    assert client.post("/api/extract", json={"text": "short"}).status_code == 400


def test_story_needs_consent_and_checks(client):
    r = rec(client)
    assert client.post("/api/stories", json={"text": STORY, "record": r}).status_code == 400
    assert client.post("/api/stories", json={"text": STORY, "record": {**r, "rent_start": 400000}, "consent": True}).status_code == 409
    assert client.post("/api/stories", json={"text": STORY, "record": {**r, "rent_start": "abc"}, "consent": True}).status_code == 400
    ok = client.post("/api/stories", json={"text": STORY, "record": {**r, "capital": 25000}, "consent": True})
    assert ok.status_code == 201
    s = store.story(ok.json["id"])
    assert s["status"] == "pending" and s["record"]["capital"]["evidence"] == "confirmed by the speaker"
    assert ok.json["id"] not in [x["id"] for x in client.get("/api/stories").json["stories"]]


def test_desk_is_local_or_keyed(client, monkeypatch):
    assert client.get("/api/desk").status_code == 200
    assert client.get("/api/desk", headers={"Host": "public.example.com"}).status_code == 403
    monkeypatch.setenv("ANUBHAV_DESK_KEY", "k")
    assert client.get("/api/desk").status_code == 403
    assert client.get("/api/desk", headers={"X-Desk-Key": "k"}).status_code == 200


def test_documents(client):
    assert client.get("/report").status_code == 404
    join(client)
    assert "₹10,000" in client.get("/report").text and "Udyam" in client.get("/csc").text
    assert client.get("/loan-file").status_code == 404
    client.post("/api/chat", json={"text": "load practice days"})
    assert "PRACTICE DATA" in client.get("/loan-file").text


def test_menu_page_escapes_and_hides(client):
    join(client)
    for t in ("sold 10 meals at 60", "shop name <script>x</script>"): client.post("/api/chat", json={"text": t})
    url = client.post("/api/chat", json={"text": "my menu link"}).json["messages"][0]["links"][0]["url"]
    page = client.get(url).text
    assert "₹60" in page and "<script>" not in page and "20,000" not in page


def test_founders_are_separate(client):
    from anubhav.server import create_app
    join(client); other = create_app().test_client(); other.get("/")
    assert other.get("/api/history").json["messages"] == [] and other.get("/report").status_code == 404
    assert client.get("/report?t=forged").status_code == 403


def test_whatsapp(client, monkeypatch):
    for k in whatsapp.KEYS: monkeypatch.setenv(k, "s")
    sent = []; monkeypatch.setattr(whatsapp, "send", sent.append)
    def post(i, m, sig=None):
        b = json.dumps({"entry": [{"changes": [{"value": {"messages": [{"id": i, "from": "919876543210", **m}]}}]}]}).encode()
        return client.post("/whatsapp", data=b, content_type="application/json", headers={"X-Hub-Signature-256": sig or "sha256=" + hmac.new(b"s", b, hashlib.sha256).hexdigest()})
    txt = lambda t: {"type": "text", "text": {"body": t}}
    assert post("1", txt("hi"), "sha256=bad").status_code == 403 and not sent
    post("2", txt("hi")); n = len(sent); post("2", txt("hi"))
    assert n == 2 and len(sent) == n                       # a repeat is ignored
    for i, t in enumerate(("English", "tiffin", "Fairlands", "20000", "no", "yes", "skip", "money")): post(f"m{i}", txt(t))
    link = next(p["text"]["body"] for p in sent if p["type"] == "text" and "/report?t=" in p["text"]["body"]).split("project report: ")[1].split()[0]
    from anubhav.server import create_app
    assert create_app().test_client().get(link.replace("http://localhost", "")).status_code == 200
    post("v", {"type": "audio", "audio": {}}); assert "type your message" in sent[-1]["text"]["body"]
    assert all(len(r["title"]) <= 24 for p in sent if p["type"] == "interactive" for r in p["interactive"]["action"]["sections"][0]["rows"])
    assert client.get("/whatsapp?hub.mode=subscribe&hub.verify_token=s&hub.challenge=42").text == "42"


def test_entries_typed_on_the_accounts_page(client):
    from datetime import date, timedelta
    today, add = date.today(), lambda **k: client.post("/api/entries", json={"kind": "expense", "item": "Rice", "amount": 900, "day": date.today().isoformat(), **k})
    assert add().status_code == 201 and add(kind="sale", item="meals", amount=2400, day=(today - timedelta(1)).isoformat()).status_code == 201
    s = client.get("/api/summary").json
    assert s["recorded"] == 2 and s["days"][0]["sales"] == 2400 and s["days"][1]["spent"] == 900 and s["steps"]["daily"]
    for bad in ({"kind": "gift"}, {"item": " "}, {"amount": "lots"}, {"amount": -5}, {"amount": "nan"}, {"day": (today + timedelta(1)).isoformat()}, {"day": "soon"}):
        assert add(**bad).status_code == 400, bad
    add(), add()
    assert add(amount=9000).status_code == 409 and add(amount=9000, sure=True).status_code == 201
    assert client.post("/api/entries/undo", json={}).json["ok"]
    assert max(e["amount"] for e in client.get("/api/summary").json["entries"] if e["kind"] == "expense") == 900
    for _ in range(4): client.post("/api/entries/undo", json={})
    assert client.post("/api/entries/undo", json={}).status_code == 404


def test_whole_questions(client):
    join(client)
    ask = lambda t: client.post("/api/chat", json={"text": t}).json["messages"][-1]
    assert "tailoring" in ask("Is tailoring profitable in Salem?")["text"]
    assert client.get("/api/me").json["profile"]["sector"] == "tiffin"  # a question does not change the plan
    assert "meals a day" in ask("How much should I sell daily?")["text"]
    assert "To start you need" in ask("How much should I invest in a mobile shop?")["text"] or "How much do you think" in ask("How much should I invest in a mobile shop?")["text"]
    ask("change my business to tailoring")
    assert client.get("/api/me").json["profile"]["sector"] == "tailoring"
