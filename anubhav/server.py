import json
import logging
import os
import re
import secrets
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Flask, abort, g, jsonify, make_response, render_template, request, send_from_directory
from itsdangerous import BadSignature, URLSafeTimedSerializer

from werkzeug.exceptions import HTTPException

from . import advice, bot, catalog, ledger, local_ai, store, whatsapp
from .auth import Auth, AuthError
from .claude_layer import Fact, StoryFacts, enabled, extract_with_claude, keep_grounded
from .extract import AREAS, FIELDS, REASONS, SECTORS, check, extract, has, numbers, scrub

logging.basicConfig(level=logging.INFO)
WEB = Path(__file__).parent / "web"
DIST = Path(__file__).parent / "dist"
LOCAL = {"localhost", "127.0.0.1", "[::1]"}
NUMERIC = {"capital", "rent_start", "rent_end", "price", "unit_cost", "orders_per_day", "months"}


def read_with_local_ai(text, rec):
    """The rules read the story first; the free AI adds what they missed. Returns None if the AI is off."""
    facts = local_ai.read_story(text)
    if facts is None:
        return None
    parsed = StoryFacts(facts=[Fact(**f) for f in facts], reasons=[])
    return {**merge_ai(keep_grounded(parsed, text), text), **rec}


def merge_ai(found, text):
    """Keep only values that the quoted words really say."""
    out = {}
    for k, v in found.items():
        value, said = v["value"], v["evidence"]
        if k in NUMERIC:
            if value not in [n[0] for n in numbers(said)] and not (k == "months" and value in [12 * n[0] for n in numbers(said)]):
                continue
        elif k == "sector":
            value = catalog.find(value) or catalog.find(said)
        elif k == "area":
            value = next((a for a, ws in AREAS.items() if has(said, ws)), None)
        elif k == "funding" and value not in ("MUDRA", "SHG", "moneylender", "own savings"):
            continue
        elif k == "lesson":
            value = said
        if value:
            out[k] = {"value": value, "evidence": said}
    return out


def secret():
    if os.environ.get("ANUBHAV_SECRET"):
        return os.environ["ANUBHAV_SECRET"]
    f = Path(store.db_path()).with_suffix(".key")
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip()


def create_app():
    app = Flask(__name__, template_folder=str(WEB), static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
    app.jinja_env.filters["rs"] = bot.rs
    store.setup()
    signer = URLSafeTimedSerializer(secret(), salt="doc-link")

    auth = Auth(secret())

    def token():
        return request.cookies.get("session", "")

    def me():
        if "user" not in g:
            g.user = auth.user(token())
        return g.user

    def fid():
        """Who is this? A signed page link (WhatsApp), a signed-in user, or a guest cookie."""
        if request.args.get("t") and request.method == "GET" and not request.path.startswith("/api/"):
            try:
                return signer.loads(request.args["t"], max_age=86400)
            except BadSignature:
                abort(403)
        if me():
            return me()["founder"]
        c = request.cookies.get("anubhav", "")
        # Once a guest signs up, the old guest cookie must no longer open that account.
        return c if re.fullmatch(r"web_[\w-]{32}", c) and not auth.claimed(c) else None

    def cookie(r, name, value, days):
        r.set_cookie(name, value, max_age=days * 86400, httponly=True, samesite="Lax", secure=request.is_secure)
        return r

    def guest(r):
        return cookie(r, "anubhav", "web_" + secrets.token_urlsafe(24), 365)

    def signed_in(tok, status=200, **extra):
        r = jsonify(ok=True, **extra)
        r.status_code = status
        return guest(cookie(r, "session", tok, 30))

    @app.before_request
    def same_site():
        """Second guard besides SameSite cookies: other websites may not post here."""
        o = request.headers.get("Origin")
        if request.method == "POST" and request.path.startswith("/api/") and o and o.split("://")[-1] != request.host:
            abort(403, "Wrong origin")

    @app.errorhandler(AuthError)
    def auth_error(e):
        return jsonify(error=e.code), e.status

    def profile():
        f = fid()
        p, _ = store.load(f) if f else (None, None)
        if not p or "sector" not in p or "savings" not in p:
            abort(404, "Talk to Anubhav first, then open this page.")
        return f, p

    def desk():
        """Team pages: a key if one is set, otherwise only from this computer."""
        if me() and me()["team"]:
            return
        key = os.environ.get("ANUBHAV_DESK_KEY")
        if key:
            ok = secrets.compare_digest(request.headers.get("X-Desk-Key", "").encode(), key.encode())
        else:
            ok = request.host.rsplit(":", 1)[0] in LOCAL and request.remote_addr in ("127.0.0.1", "::1")
        if not ok:
            abort(403)

    def body():
        d = request.get_json(silent=True) if request.is_json else None
        if not isinstance(d, dict):
            abort(400, "Send JSON")
        return d

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["X-Frame-Options"] = "SAMEORIGIN"
        r.headers["Referrer-Policy"] = "no-referrer"
        r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:"
        if not g.get("keep"):
            r.headers["Cache-Control"] = "no-store"
        return r

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def err(e):
        return (jsonify(error=e.description), e.code) if request.path.startswith("/api/") else (render_template("page.html", kind="error", msg=e.description), e.code)

    # --- the website (built from site/ into anubhav/dist)
    def page():
        f = DIST / "index.html"
        if not f.exists():
            return "The website is not built. Run: cd site; npm install; npm run build", 503
        r = make_response(send_from_directory(DIST, "index.html"))
        return r if fid() else guest(r)

    for n, path in enumerate(["/", "/login", "/signup", "/reset", "/how", "/privacy", "/help", "/app", "/app/<part>"]):
        app.add_url_rule(path, f"page{n}", lambda part=None: page())
    app.add_url_rule("/paper.css", "paper", lambda: send_from_directory(WEB, "paper.css"))

    @app.get("/assets/<path:name>")
    def assets(name):
        r = send_from_directory(DIST / "assets", name)
        g.keep = True
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable"  # names carry a content hash
        return r

    @app.get("/favicon.svg")
    def icon():
        return send_from_directory(DIST, "favicon.svg")

    # --- accounts
    @app.post("/api/auth/signup")
    def signup():
        d, f = body(), None if me() else fid()
        tok, code = auth.signup(d.get("name"), d.get("phone"), d.get("password"), f or "web_" + secrets.token_urlsafe(24))
        auth.logout(token())  # a new account on this device ends the old session here
        return signed_in(tok, 201, recovery=code)

    @app.post("/api/auth/login")
    def login():
        d = body()
        tok = auth.login(d.get("phone"), d.get("password"), request.remote_addr or "")
        auth.logout(token())
        return signed_in(tok)

    @app.post("/api/auth/reset")
    def reset():
        d = body()
        tok, code = auth.reset(d.get("phone"), d.get("code"), d.get("password"), request.remote_addr or "")
        return signed_in(tok, recovery=code)

    @app.post("/api/auth/logout")
    def logout():
        body()
        auth.logout(token())
        r = guest(jsonify(ok=True))
        r.delete_cookie("session")
        return r

    def must():
        return me() or abort(401, "login")

    @app.post("/api/auth/password")
    def password():
        d, u = body(), must()
        return signed_in(auth.change(u, d.get("old"), d.get("new")))

    @app.post("/api/auth/delete")
    def delete():
        d, u = body(), must()
        auth.delete(u, d.get("password"))
        store.forget(u["founder"])
        r = guest(jsonify(ok=True))
        r.delete_cookie("session")
        return r

    @app.post("/api/profile")
    def set_profile():
        d, f = body(), fid() or abort(400, "Reload the page")
        if "name" in d:
            auth.rename(must()["id"], d["name"])
        p, st = store.load(f)
        p, st = p or {}, st or {}
        if d.get("lang") in ("en", "ta"):
            p["lang"] = d["lang"]
        if isinstance(d.get("shop"), str):
            p["shop"] = scrub(" ".join(d["shop"].split()))[:40]
        store.save(f, p, st)
        return jsonify(ok=True)

    def team():
        try:
            desk()
            return True
        except HTTPException:
            return False

    @app.get("/api/me")
    def whoami():
        f, u = fid(), me()
        p = (store.load(f)[0] if f else None) or {}
        return jsonify(user={"name": u["name"], "tail": u["tail"]} if u else None, team=team(), lang=p.get("lang"), claude=enabled(),
                       profile={k: p.get(k) for k in ("sector", "area", "home", "savings", "shop")}, joined=all(k in p for k in bot.Talk.ASK))

    @app.get("/api/summary")
    def summary():
        f = fid()
        p = (store.load(f)[0] if f else None) or {}
        rows = store.ledger(f) if f else []
        seen, real, reg = p.get("seen", []), [r for r in rows if not r["demo"]], p.get("reg", {})
        days = {}
        for r in rows:
            d = days.setdefault(r["day"], {"day": r["day"], "sales": 0, "spent": 0})
            if r["kind"] != "waste":
                d["sales" if r["kind"] == "sale" else "spent"] += r["amount"]
        steps = {"join": all(k in p for k in bot.Talk.ASK), "idea": "idea" in seen, "place": "place" in seen or bool(p.get("area") or p.get("home")), "money": "money" in seen,
                 "register": bool(reg), "mentor": bool(f and store.calls(f)), "daily": bool(real), "grow": len(days) >= 60}
        return jsonify(steps=steps, days=[days[k] for k in sorted(days)][-60:], recorded=len(days), practice=len(real) < len(rows),
                       week=ledger.week(f, p) if rows else None,
                       entries=[{k: r[k] for k in ("day", "kind", "item", "qty", "amount", "demo")} for r in rows[::-1][:40]],
                       calls=[{k: c[k] for k in ("id", "slot", "status", "rating")} for c in (store.calls(f) if f else [])],
                       menu=f"/m/{p['menu_slug']}" if p.get("menu_slug") else None)

    @app.post("/api/entries")
    def add_entry():
        """One income, expense or waste line typed on the Accounts page."""
        d, f = body(), fid() or abort(400, "Reload the page")
        item = " ".join(scrub(str(d.get("item") or "")).lower().split())[:40]
        if d.get("kind") not in ("sale", "expense"):
            abort(400, "Choose income or expense.")
        if not item:
            abort(400, "Write what it was for.")
        try:
            amount, day = float(d.get("amount")), date.fromisoformat(str(d.get("day")))
        except (TypeError, ValueError):
            abort(400, "Check the amount and the date.")
        if not 0 < amount < 1e7:
            abort(400, "Check the amount and the date.")
        if not date.today() - timedelta(days=366) <= day <= date.today():
            abort(400, "Choose a day in the past year, up to today.")
        e = {"kind": d["kind"], "item": item, "qty": None, "amount": amount, "each": None}
        odd = ledger.doubts([e], {}, store.ledger(f))
        if odd and d.get("sure") is not True:
            return jsonify(error="Please check this amount.", usual=odd[0][1]), 409
        if store.load(f)[0] is None:
            store.save(f, {}, {})
        store.add_entries(f, day.isoformat(), [e], f"{item} {bot.rs(amount)}, Accounts page, {datetime.now():%H:%M:%S.%f}")
        return jsonify(ok=True), 201

    @app.post("/api/entries/undo")
    def undo_entry():
        """Takes back the latest real entry. Practice days are never touched here."""
        body()
        f = fid()
        if not f or not any(not r["demo"] for r in store.ledger(f)):
            abort(404, "There is nothing to remove.")
        return jsonify(ok=True, said=store.undo_last(f))

    @app.get("/api/places")
    def places():
        s = request.args.get("sector")
        return jsonify({**advice.places(s or "tiffin"), "weights": advice.WEIGHTS})

    @app.post("/api/chat")
    def chat():
        f, t = fid(), body().get("text")
        if not f or not isinstance(t, str) or not t.strip():
            abort(400, "Nothing to answer")
        msgs = bot.reply(f, t)
        return jsonify(messages=msgs, lang=(store.load(f)[0] or {}).get("lang"))

    @app.get("/api/answer/<ticket>")
    def answer(ticket):
        """The free AI's reply so far."""
        f = fid()
        j = local_ai.look(ticket, f) if f else None
        if j and (j["ok"] or not j["done"]):
            return jsonify(text=j["text"], done=j["done"])
        return jsonify(text=bot.SORRY[bool(f) and (store.load(f)[0] or {}).get("lang") == "ta"], done=True)

    @app.get("/api/history")
    def history():
        f = fid()
        p = (store.load(f)[0] if f else None) or {}
        return jsonify(messages=store.history(f) if f else [], lang=p.get("lang"), claude=enabled())

    @app.get("/api/stories")
    def lib():
        return jsonify(stories=store.stories(), sectors=list(SECTORS), areas=list(AREAS), reasons=list(REASONS), fields=FIELDS)

    def doubts(rec):
        return check(rec, advice.usual(rec.get("sector", {}).get("value")))

    def read(text):
        rec = extract_with_claude(text)
        if rec:
            return rec, "claude"
        return extract(text), "rules"

    @app.post("/api/extract")
    def ext():
        t = body().get("text")
        if not isinstance(t, str) or not 20 <= len(t.strip()) <= 5000:
            abort(400, "Please tell a little more (20 to 5000 letters).")
        t = scrub(t.strip())
        rec, by = read(t)
        return jsonify(text=t, record=rec, doubts=doubts(rec), by=by, more=by == "rules" and local_ai.ready())

    @app.post("/api/extract/more")
    def ext_more():
        """The free AI reads the same story. It fills gaps, and a figure it reads differently is put back to the owner."""
        t = body().get("text")
        if not isinstance(t, str) or not 20 <= len(t.strip()) <= 5000:
            abort(400, "Please tell a little more (20 to 5000 letters).")
        t = scrub(t.strip())
        rules = extract(t)
        found = read_with_local_ai(t, {})
        if found is None:
            return jsonify(record=rules, doubts=doubts(rules), by="rules")
        rec = {**found, **rules}
        ask = doubts(rec)
        for k in NUMERIC & found.keys() & rules.keys():
            if found[k]["value"] != rules[k]["value"] and not any(d["field"] == k for d in ask):
                ask.append({"field": k, "value": rules[k]["value"], "problem": "was read in two ways", "suggest": found[k]["value"]})
        return jsonify(record={k: {**v, "by": "rules" if k in rules else "ai"} for k, v in rec.items()}, doubts=ask, by="ai")

    @app.post("/api/stories")
    def share():
        d = body()
        t, fix = d.get("text"), d.get("record")
        if d.get("consent") is not True:
            abort(400, "Consent is needed to share a story.")
        if not isinstance(t, str) or not 20 <= len(t.strip()) <= 5000 or not isinstance(fix, dict):
            abort(400, "The story is missing.")
        t = scrub(t.strip())
        base, rec = extract(t), {}
        for k, v in fix.items():  # what the speaker confirmed on screen, re-validated here
            if k not in FIELDS or v in (None, "", []):
                continue
            if k in NUMERIC:
                try:
                    v = float(v)
                    if not 0 < v < 1e8:
                        raise ValueError
                except (TypeError, ValueError):
                    abort(400, f"{k} must be a number")
                v = int(v) if v == int(v) else v
            elif k == "reasons":
                v = [x for x in v if x in REASONS] if isinstance(v, list) else []
            elif k == "outcome":
                if v not in ("closed", "running"):
                    abort(400, "outcome must be closed or running")
            else:
                v = scrub(str(v))[:300]
            same = base.get(k, {}).get("value") == v
            rec[k] = {"value": v, "evidence": base[k]["evidence"] if same else "confirmed by the speaker"}
        if "sector" not in rec or "outcome" not in rec:
            abort(400, "Business and outcome are needed.")
        left = [x for x in doubts(rec) if x["value"] is not None]
        if left and d.get("sure") is not True:
            return jsonify(error="Please check these amounts.", doubts=left), 409
        return jsonify(id=store.add_story(t, rec, "shared", owner=fid(), mentor=d.get("mentor") is True)), 201

    # --- team desk
    @app.get("/api/desk")
    def desk_list():
        desk()
        cs = [{k: c[k] for k in ("id", "story", "slot", "question", "status", "fee", "rating")} for c in store.calls()]
        return jsonify(pending=store.stories("pending"), calls=cs)

    @app.post("/api/desk/story/<int:sid>")
    def desk_story(sid):
        desk()
        st = body().get("status")
        if st not in ("approved", "rejected"):
            abort(400, "Unknown status")
        return jsonify(ok=bool(store.set_story_status(sid, st)))

    @app.post("/api/desk/call/<int:cid>")
    def desk_call(cid):
        desk()
        if not store.move_call(cid, body().get("status")):
            abort(400, "That step is not possible now")
        return jsonify(ok=True)

    # --- printable pages
    @app.get("/report")
    def report():
        f, p = profile()
        ev = advice.evidence(p["sector"], p.get("area"))
        return render_template("page.html", kind="report", p=p, name=catalog.name(p["sector"])[0], plan=advice.unit_plan(p), m=advice.money(p), ev=ev, today=date.today(), a=advice)

    @app.get("/csc")
    def csc():
        f, p = profile()
        return render_template("page.html", kind="csc", p=p, name=catalog.name(p["sector"])[0], regs=advice.registrations(p, ledger.yearly_sales(f)), today=date.today())

    @app.get("/loan-file")
    def loan():
        f, p = profile()
        rows = store.ledger(f)
        if ledger.record_days(f) < 60:
            abort(404, "The loan file needs at least 60 days of records.")
        ms = ledger.months(f)
        return render_template("page.html", kind="loan", p=p, name=catalog.name(p["sector"])[0], months=ms, days=ledger.record_days(f), demo=sum(r["demo"] for r in rows) > 0,
                               first=rows[0]["day"], last=rows[-1]["day"], tot=ledger.totals(rows), today=date.today())

    @app.get("/m/<slug>")
    def menu(slug):
        _, p = store.by_slug(slug)
        if not p:
            abort(404, "This menu does not exist.")
        return render_template("page.html", kind="menu", shop=p.get("shop") or catalog.name(p["sector"])[0].title(), area=p.get("area"), items=p.get("prices", {}))

    # --- WhatsApp
    @app.get("/whatsapp")
    def wa_verify():
        if whatsapp.ready() and request.args.get("hub.mode") == "subscribe" and secrets.compare_digest(request.args.get("hub.verify_token", "").encode(), os.environ["WHATSAPP_VERIFY_TOKEN"].encode()):
            return request.args.get("hub.challenge", ""), 200, {"Content-Type": "text/plain"}
        abort(403)

    @app.post("/whatsapp")
    def wa_in():
        if not whatsapp.ready() or not whatsapp.signed(request.get_data(), request.headers.get("X-Hub-Signature-256")):
            abort(403)
        root = os.environ.get("PUBLIC_URL", request.host_url).rstrip("/")
        def link(u, f):
            return u if u.startswith("http") else root + u + ("" if u.startswith("/m/") else "?t=" + signer.dumps(f))
        whatsapp.receive(request.get_json(silent=True) or {}, link)
        return "ok"

    return app
