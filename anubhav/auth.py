"""Accounts and sessions.

The mobile number is the login name but is never stored: only a keyed hash and its last two
digits. Passwords and recovery codes are hashed with scrypt. Session tokens are random, kept
hashed in the database, and can be ended from any device. No SMS service is connected, so a
one-time recovery code replaces "send me an OTP".
"""
import hashlib
import hmac
import re
import secrets
import time

from werkzeug.security import check_password_hash, generate_password_hash

from .store import db, now

DAYS = 30
MAX_TRIES, WINDOW = 6, 15 * 60
COMMON = {"password", "password1", "12345678", "123456789", "1234567890", "11111111", "qwertyui", "anubhav1", "anubhav123", "iloveyou"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, tail TEXT NOT NULL, name TEXT NOT NULL,
  password TEXT NOT NULL, recovery TEXT NOT NULL, founder TEXT UNIQUE NOT NULL, team INTEGER DEFAULT 0, created TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user INTEGER NOT NULL REFERENCES users(id), expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tries(who TEXT, at REAL);
CREATE INDEX IF NOT EXISTS tries_who ON tries(who, at);
"""
_DUMMY = generate_password_hash(secrets.token_hex(8))


class AuthError(ValueError):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


sha = lambda s: hashlib.sha256(s.encode()).hexdigest()


class Auth:
    def __init__(self, key):
        self.key = key.encode()
        with db() as c:
            c.executescript(SCHEMA)

    def phone(self, raw):
        d = re.sub(r"[\s-]", "", str(raw or ""))
        d = re.sub(r"^(\+91|91(?=\d{10}$)|0(?=\d{10}$))", "", d)
        if not re.fullmatch(r"[6-9]\d{9}", d):
            raise AuthError("phone")
        return d

    def _hash(self, phone):
        return hmac.new(self.key, ("phone:" + phone).encode(), hashlib.sha256).hexdigest()

    @staticmethod
    def _password(p):
        if not isinstance(p, str) or not 8 <= len(p) <= 128:
            raise AuthError("password_short")
        if p.lower() in COMMON or len(set(p)) < 4:
            raise AuthError("password_common")
        return generate_password_hash(p)

    @staticmethod
    def _code():
        a = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
        return "-".join("".join(secrets.choice(a) for _ in range(4)) for _ in range(3))

    def _limit(self, *who):
        with db() as c:
            c.execute("DELETE FROM tries WHERE at<?", (time.time() - WINDOW,))
            for w, top in who:
                if c.execute("SELECT count(*) FROM tries WHERE who=?", (w,)).fetchone()[0] >= top:
                    raise AuthError("too_many", 429)

    def _fail(self, *who):
        with db() as c:
            c.executemany("INSERT INTO tries VALUES(?,?)", [(w, time.time()) for w, _ in who])

    def signup(self, name, phone, password, founder):
        name = " ".join(str(name or "").split())
        if not 2 <= len(name) <= 60:
            raise AuthError("name")
        d = self.phone(phone)
        pw, code = self._password(password), self._code()
        with db() as c:
            if c.execute("SELECT 1 FROM users WHERE phone=?", (self._hash(d),)).fetchone():
                raise AuthError("taken", 409)
            uid = c.execute("INSERT INTO users(phone,tail,name,password,recovery,founder,created) VALUES(?,?,?,?,?,?,?)",
                            (self._hash(d), d[-2:], name, pw, generate_password_hash(code), founder, now())).lastrowid
        return self._session(uid), code

    def login(self, phone, password, ip):
        h = self._hash(self.phone(phone))
        who = ((h, MAX_TRIES), ("ip:" + sha(ip), MAX_TRIES * 5))
        self._limit(*who)
        with db() as c:
            u = c.execute("SELECT * FROM users WHERE phone=?", (h,)).fetchone()
        # Same work and same answer whether or not the number exists.
        good = check_password_hash(u["password"] if u else _DUMMY, str(password or "")[:128])
        if not (u and good):
            self._fail(*who)
            raise AuthError("wrong", 401)
        with db() as c:
            c.execute("DELETE FROM tries WHERE who=?", (h,))
        return self._session(u["id"])

    def reset(self, phone, code, password, ip):
        h = self._hash(self.phone(phone))
        who = ((h, MAX_TRIES), ("ip:" + sha(ip), MAX_TRIES * 5))
        self._limit(*who)
        with db() as c:
            u = c.execute("SELECT * FROM users WHERE phone=?", (h,)).fetchone()
        good = check_password_hash(u["recovery"] if u else _DUMMY, str(code or "").strip().upper()[:40])
        if not (u and good):
            self._fail(*who)
            raise AuthError("wrong_code", 401)
        pw, new = self._password(password), self._code()
        with db() as c:
            c.execute("UPDATE users SET password=?, recovery=? WHERE id=?", (pw, generate_password_hash(new), u["id"]))
            c.execute("DELETE FROM sessions WHERE user=?", (u["id"],))
            c.execute("DELETE FROM tries WHERE who=?", (h,))
        return self._session(u["id"]), new

    def change(self, user, old, new):
        if not check_password_hash(user["password"], str(old or "")[:128]):
            raise AuthError("wrong", 401)
        pw = self._password(new)
        with db() as c:
            c.execute("UPDATE users SET password=? WHERE id=?", (pw, user["id"]))
            c.execute("DELETE FROM sessions WHERE user=?", (user["id"],))
        return self._session(user["id"])

    def _session(self, uid):
        t = secrets.token_urlsafe(32)
        with db() as c:
            c.execute("DELETE FROM sessions WHERE expires<?", (time.time(),))
            c.execute("INSERT INTO sessions VALUES(?,?,?)", (sha(t), uid, time.time() + DAYS * 86400))
        return t

    def user(self, token):
        if not token:
            return None
        with db() as c:
            r = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user WHERE s.token=? AND s.expires>?", (sha(token), time.time())).fetchone()
        return dict(r) if r else None

    def logout(self, token):
        with db() as c:
            c.execute("DELETE FROM sessions WHERE token=?", (sha(token or ""),))

    def rename(self, uid, name):
        name = " ".join(str(name or "").split())
        if not 2 <= len(name) <= 60:
            raise AuthError("name")
        with db() as c:
            c.execute("UPDATE users SET name=? WHERE id=?", (name, uid))

    def delete(self, user, password):
        if not check_password_hash(user["password"], str(password or "")[:128]):
            raise AuthError("wrong", 401)
        with db() as c:
            c.execute("DELETE FROM sessions WHERE user=?", (user["id"],))
            c.execute("DELETE FROM users WHERE id=?", (user["id"],))

    def claimed(self, founder):
        with db() as c:
            return bool(c.execute("SELECT 1 FROM users WHERE founder=?", (founder,)).fetchone())

    def make_team(self, phone):
        with db() as c:
            return c.execute("UPDATE users SET team=1 WHERE phone=?", (self._hash(self.phone(phone)),)).rowcount
