"""SQLite storage: founders, stories, ledger, mentor calls, tasks."""
import json
from functools import lru_cache
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_lock = threading.RLock()
_ready = set()
_keep = {}  # one idle connection, so closing the others does not rebuild the WAL file every time (slow on Windows)

SCHEMA = """
CREATE TABLE IF NOT EXISTS founders(id TEXT PRIMARY KEY, profile TEXT NOT NULL, state TEXT NOT NULL, created TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, founder TEXT, who TEXT, body TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS stories(id INTEGER PRIMARY KEY, text TEXT NOT NULL, record TEXT NOT NULL,
  origin TEXT NOT NULL, status TEXT NOT NULL, owner TEXT, mentor INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, founder TEXT, day TEXT, kind TEXT, item TEXT,
  qty REAL, amount REAL, said TEXT, demo INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ledger_f ON ledger(founder, day);
CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, founder TEXT, story INTEGER, slot TEXT, question TEXT,
  status TEXT, fee INTEGER, rating INTEGER, created TEXT);
"""


def db_path():
    return os.environ.get("ANUBHAV_DB", str(ROOT / "data" / "anubhav.db"))


@contextmanager
def db():
    with _lock:
        c = sqlite3.connect(db_path(), timeout=10)
        c.row_factory = sqlite3.Row
        try:
            if db_path() not in _ready or not c.execute("SELECT 1 FROM sqlite_master WHERE name='calls'").fetchone():
                c.execute("PRAGMA journal_mode=WAL")
                c.executescript(SCHEMA)
                _ready.add(db_path())
            if db_path() not in _keep:
                for old in list(_keep):
                    _keep.pop(old).close()
                k = _keep[db_path()] = sqlite3.connect(db_path(), check_same_thread=False)
                k.execute("SELECT 1 FROM sqlite_master").fetchall()
            c.execute("PRAGMA synchronous=NORMAL")
            yield c
            c.commit()
        finally:
            c.close()


def now():
    return datetime.now().isoformat(timespec="seconds")


@lru_cache(512)
def _read(text):
    from .extract import extract
    return json.dumps(extract(text), ensure_ascii=False)


def setup():
    """Create tables, then add any demo story this database does not have yet. Nothing already there is changed."""
    with db() as c:
        have = {r[0] for r in c.execute("SELECT text FROM stories WHERE origin='demo'")}
        for s in json.loads((ROOT / "data" / "demo_stories.json").read_text(encoding="utf-8")):
            if s["text"] in have:
                continue
            c.execute("INSERT INTO stories(text,record,origin,status,mentor,created) VALUES(?,?,?,?,?,?)",
                      (s["text"], _read(s["text"]), "demo", "approved",
                       int(s.get("mentor", 0)), now()))


# --- founders
def load(fid):
    with db() as c:
        r = c.execute("SELECT * FROM founders WHERE id=?", (fid,)).fetchone()
    return (json.loads(r["profile"]), json.loads(r["state"])) if r else (None, None)


def save(fid, profile, state):
    with db() as c:
        c.execute("INSERT INTO founders VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET profile=excluded.profile, state=excluded.state",
                  (fid, json.dumps(profile, ensure_ascii=False), json.dumps(state, ensure_ascii=False), now()))


def by_slug(slug):
    with db() as c:
        for r in c.execute("SELECT id, profile FROM founders"):
            p = json.loads(r["profile"])
            if p.get("menu_slug") == slug:
                return r["id"], p
    return None, None


def forget(fid):
    """Erase a founder. Their un-approved stories go too; approved ones hold no identity and are unlinked."""
    with db() as c:
        for t in ("ledger", "calls", "messages"):
            c.execute(f"DELETE FROM {t} WHERE founder=?", (fid,))
        c.execute("DELETE FROM stories WHERE owner=? AND status!='approved'", (fid,))
        c.execute("UPDATE stories SET owner=NULL, mentor=0 WHERE owner=?", (fid,))
        c.execute("DELETE FROM founders WHERE id=?", (fid,))


def log(fid, who, body):
    """Returns the row, so an answer that is still being written can be filled in later."""
    with db() as c:
        return c.execute("INSERT INTO messages(founder,who,body,at) VALUES(?,?,?,?)", (fid, who, json.dumps(body, ensure_ascii=False), now())).lastrowid


def amend(row, fid, body):
    """Fill in a finished answer. Does nothing if the person has deleted their data meanwhile."""
    with db() as c:
        c.execute("UPDATE messages SET body=? WHERE id=? AND founder=? AND who='bot'", (json.dumps(body, ensure_ascii=False), row, fid))


def history(fid):
    with db() as c:
        rows = c.execute("SELECT * FROM (SELECT * FROM messages WHERE founder=? ORDER BY id DESC LIMIT 60) ORDER BY id", (fid,)).fetchall()
    return [{"who": r["who"], **json.loads(r["body"])} for r in rows]


# --- stories
def _story(r):
    rec = json.loads(r["record"])
    return {"id": r["id"], "text": r["text"], "record": rec, "origin": r["origin"], "status": r["status"],
            "mentor": bool(r["mentor"]), **{k: v["value"] for k, v in rec.items()}}


def stories(status="approved", **eq):
    with db() as c:
        rows = c.execute("SELECT * FROM stories WHERE status=? ORDER BY id", (status,)).fetchall()
    out = [_story(r) for r in rows]
    return [s for s in out if all(s.get(k) == v for k, v in eq.items())]


def story(sid):
    with db() as c:
        r = c.execute("SELECT * FROM stories WHERE id=?", (sid,)).fetchone()
    return _story(r) if r else None


def add_story(text, record, origin, owner=None, mentor=False):
    with db() as c:
        return c.execute("INSERT INTO stories(text,record,origin,status,owner,mentor,created) VALUES(?,?,?,?,?,?,?)",
                         (text, json.dumps(record, ensure_ascii=False), origin, "pending", owner, int(mentor), now())).lastrowid


def set_story_status(sid, status):
    with db() as c:
        return c.execute("UPDATE stories SET status=? WHERE id=? AND status='pending'", (status, sid)).rowcount


# --- ledger
def add_entries(fid, day, entries, said, demo=0):
    with db() as c:
        c.executemany("INSERT INTO ledger(founder,day,kind,item,qty,amount,said,demo) VALUES(?,?,?,?,?,?,?,?)",
                      [(fid, e.get("day", day), e["kind"], e["item"], e.get("qty"), e["amount"], said, demo) for e in entries])


def undo_last(fid):
    with db() as c:
        r = c.execute("SELECT day, said, demo FROM ledger WHERE founder=? ORDER BY demo, id DESC LIMIT 1", (fid,)).fetchone()
        if not r:
            return None
        if r["demo"]:
            c.execute("DELETE FROM ledger WHERE founder=? AND demo=1", (fid,))
        else:
            c.execute("DELETE FROM ledger WHERE founder=? AND day=? AND said=? AND demo=0", (fid, r["day"], r["said"]))
        return r["said"]


def ledger(fid):
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM ledger WHERE founder=? ORDER BY day, id", (fid,))]


# --- mentor calls
def add_call(fid, sid, slot, question, fee):
    with db() as c:
        return c.execute("INSERT INTO calls(founder,story,slot,question,status,fee,created) VALUES(?,?,?,?,?,?,?)",
                         (fid, sid, slot, question, "requested", fee, now())).lastrowid


def calls(fid=None):
    with db() as c:
        q = ("SELECT * FROM calls WHERE founder=? ORDER BY id", (fid,)) if fid else ("SELECT * FROM calls ORDER BY id DESC", ())
        return [dict(r) for r in c.execute(*q)]


NEXT = {"requested": ("confirmed", "declined"), "confirmed": ("done", "declined")}


def move_call(cid, status):
    with db() as c:
        r = c.execute("SELECT status FROM calls WHERE id=?", (cid,)).fetchone()
        if not r or status not in NEXT.get(r["status"], ()):
            return False
        c.execute("UPDATE calls SET status=? WHERE id=?", (status, cid))
        return True


def rate_call(fid, cid, rating):
    with db() as c:
        return c.execute("UPDATE calls SET rating=? WHERE id=? AND founder=? AND status='done'", (rating, cid, fid)).rowcount
