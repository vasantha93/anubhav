import sqlite3
import pytest
from anubhav import store
from test_web import join

PW, PHONE = "marudhani 42", "98765 43210"
post = lambda c, p, **d: c.post("/api/" + p, json=d)
new = lambda c, phone=PHONE: post(c, "auth/signup", name="Lakshmi", phone=phone, password=PW)


def test_signup_keeps_guest_work_and_hides_phone(client):
    client.get("/"); join(client)
    r = new(client)
    assert r.status_code == 201 and len(r.json["recovery"]) == 14
    me = client.get("/api/me").json
    assert me["user"] == {"name": "Lakshmi", "tail": "10"} and me["profile"]["sector"] == "tiffin" and me["joined"]
    with sqlite3.connect(store.db_path()) as c:
        row = str(c.execute("SELECT * FROM users").fetchall()) + str(c.execute("SELECT * FROM sessions").fetchall())
    assert "9876543210" not in row and PW not in row and r.json["recovery"] not in row
    assert client.get_cookie("session").value not in row


def test_old_guest_cookie_cannot_open_the_account(app):
    a, b = app.test_client(), app.test_client()
    a.get("/"); join(a); old = a.get_cookie("anubhav").value
    new(a)
    b.set_cookie("anubhav", old)
    assert b.get("/api/me").json["profile"]["sector"] is None and not b.get("/api/history").json["messages"]


def test_login_logout_and_other_device(app):
    a, b = app.test_client(), app.test_client()
    a.get("/"); new(a)
    bad, none = post(b, "auth/login", phone=PHONE, password="nope nope"), post(b, "auth/login", phone="9000000001", password=PW)
    assert (bad.status_code, bad.json) == (none.status_code, none.json) == (401, {"error": "wrong"})
    assert post(b, "auth/login", phone="+91 9876543210", password=PW).status_code == 200
    assert b.get("/api/me").json["user"]["name"] == "Lakshmi"
    tok = b.get_cookie("session").value
    post(b, "auth/logout"); b.set_cookie("session", tok)
    assert b.get("/api/me").json["user"] is None and a.get("/api/me").json["user"]


def test_validation_and_duplicates(app):
    c = app.test_client(); c.get("/")
    for d, e in (({"phone": "12345"}, "phone"), ({"password": "short"}, "password_short"), ({"password": "password1"}, "password_common"), ({"name": " "}, "name"), ({"password": None}, "password_short")):
        r = post(c, "auth/signup", **{"name": "Lakshmi", "phone": PHONE, "password": PW, **d})
        assert r.status_code == 400 and r.json["error"] == e
    new(c)
    assert new(app.test_client()).json["error"] == "taken"


def test_guessing_is_limited(app):
    c = app.test_client(); new(app.test_client())
    codes = [post(c, "auth/login", phone=PHONE, password="guess%d xx" % i).status_code for i in range(7)]
    assert codes == [401] * 6 + [429]
    assert post(c, "auth/login", phone=PHONE, password=PW).status_code == 429


def test_reset_uses_code_once_and_ends_sessions(app):
    a, b = app.test_client(), app.test_client()
    code = new(a).json["recovery"]
    assert post(b, "auth/reset", phone=PHONE, code="AAAA-BBBB-CCCC", password="new pass 77").status_code == 401
    assert post(b, "auth/reset", phone=PHONE, code=code.lower(), password="new pass 77").status_code == 200
    assert a.get("/api/me").json["user"] is None
    assert post(a, "auth/reset", phone=PHONE, code=code, password="again pass 7").status_code == 401


def test_change_password_and_delete(app):
    a, b = app.test_client(), app.test_client()
    a.get("/"); join(a); new(a); post(b, "auth/login", phone=PHONE, password=PW)
    assert post(a, "auth/password", old="wrong one", new="fresh pass 9").status_code == 401
    assert post(a, "auth/password", old=PW, new="fresh pass 9").status_code == 200
    assert a.get("/api/me").json["user"] and b.get("/api/me").json["user"] is None
    assert post(a, "auth/delete", password=PW).status_code == 401
    assert post(a, "auth/delete", password="fresh pass 9").status_code == 200
    assert a.get("/api/me").json["profile"]["sector"] is None
    with sqlite3.connect(store.db_path()) as c:
        assert [c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("users", "founders", "messages")] == [0, 0, 0]


def test_other_sites_cannot_post_and_private_needs_login(client):
    assert client.post("/api/auth/login", json={}, headers={"Origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/chat", json={"text": "hi"}, headers={"Origin": "http://localhost"}).status_code == 200
    assert post(client, "auth/password", old="a", new="b").status_code == 401


def test_team_role(app, monkeypatch):
    from anubhav.auth import Auth
    from anubhav.server import secret
    monkeypatch.setenv("ANUBHAV_DESK_KEY", "k")
    c = app.test_client(); new(c)
    assert c.get("/api/desk").status_code == 403 and not c.get("/api/me").json["team"]
    assert Auth(secret()).make_team(PHONE) == 1
    assert c.get("/api/desk").status_code == 200


def test_summary_places_and_pages(client):
    client.get("/")
    assert client.get("/api/summary").json["recorded"] == 0
    join(client); post(client, "chat", text="check my idea"); post(client, "chat", text="load practice days")
    s = client.get("/api/summary").json
    assert s["steps"]["idea"] and s["steps"]["grow"] and not s["steps"]["daily"] and s["practice"] and len(s["days"]) == 60
    p = client.get("/api/places?sector=nonsense").json
    assert len(p["rows"]) == 10 and set(p["rows"][0]["parts"]) == set(p["weights"])
    for u in ("/", "/login", "/signup", "/app", "/app/talk", "/privacy"): assert client.get(u).status_code == 200
    assert client.get("/nothing").status_code == 404 and client.get("/assets/../server.py").status_code == 404


def test_second_account_on_the_same_device(client):
    client.get("/"); join(client); new(client)
    first = client.get_cookie("session").value
    r = post(client, "auth/signup", name="Kavitha", phone="9000000002", password=PW)
    assert r.status_code == 201
    me = client.get("/api/me").json
    assert me["user"]["name"] == "Kavitha" and me["profile"]["sector"] is None  # starts empty, nothing leaks across
    kavitha = client.get_cookie("session").value
    client.set_cookie("session", first)
    assert client.get("/api/me").json["user"] is None  # the old session ended
    client.set_cookie("session", kavitha)
    assert post(client, "auth/signup", name="X Y", phone=PHONE, password=PW).status_code == 409
    assert client.get("/api/me").json["user"]["name"] == "Kavitha"  # a failed try does not log anyone out
    assert post(client, "auth/login", phone=PHONE, password=PW).status_code == 200
    me = client.get("/api/me").json
    assert me["user"]["name"] == "Lakshmi" and me["profile"]["sector"] == "tiffin"  # first account is intact
