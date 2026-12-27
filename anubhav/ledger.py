"""Daily voice notes -> accounts. Doubtful amounts are questioned before they are saved."""
import re
from collections import defaultdict
from datetime import date, timedelta
from statistics import median

from . import store
from .extract import numbers

SOLD = ["sold", "sale", "sales", "delivered", "stitched", "repaired", "earned", "விற்ற", "விற்பனை", "கொடுத்த", "தைத்த", "வந்தது"]
SPENT = ["bought", "paid", "spent", "purchased", "buy", "வாங்கி", "செலவு", "கட்டி", "கொடுத்து வாங்க"]
WASTE = ["wasted", "threw", "unsold", "left over", "leftover", "வீணா", "மீதி", "மீந்த", "கொட்டி"]
UNITS = r"kgs?|kilos?|litres?|liters?|metres?|meters?|packets?|dozen|கிலோ|லிட்டர்|மீட்டர்|பாக்கெட்"
STOP = set("""i we today for at each per rs rupees rupee of the a an to and my some worth on in with total cost costing it was were
is from meals_ இன்று ரூபாய் ரூபாய்க்கு ரூபாயில் ஒரு நான் மற்றும் வீதம் ஒன்று க்கு மேல் ஆனது""".split())
SAME = {"meals": "meal", "blouses": "blouse", "tiffins": "tiffin", "phones": "phone", "plates": "plate", "shirts": "shirt",
        "vegetables": "vegetable", "idlis": "idli", "dosas": "dosa", "parcels": "parcel", "சாப்பாடு": "meal", "பிளவுஸ்": "blouse",
        "தோசை": "dosa", "இட்லி": "idli", "அரிசி": "rice", "எண்ணெய்": "oil", "கேஸ்": "gas", "காய்கறி": "vegetable", "வாடகை": "rent",
        "நூல்": "thread", "துணி": "cloth", "டிபன்": "tiffin", "பால்": "milk"}


def looks_like(text):
    low = text.lower()
    return bool(numbers(text)) and any(w in low for w in SOLD + SPENT + WASTE)


def _kind(clause):
    low = clause.lower()
    hits = [(low.find(w), k) for k, ws in (("waste", WASTE), ("sale", SOLD), ("expense", SPENT)) for w in ws if w in low]
    return min(hits)[1] if hits else None


def parse(text, prices=None):
    """-> [{"kind","item","qty","amount" or None,"each"}]"""
    prices, out, kind = prices or {}, [], None
    clauses = [c for c in re.split(r"(?:,(?!\d)|\band\b|;|\.(?!\d)|\n|மற்றும்)", text) if numbers(c)]
    kinds = [_kind(c) for c in clauses]
    tamil = bool(re.search(r"[\u0B80-\u0BFF]", text))
    for i, c in enumerate(clauses):
        # English verbs lead ("bought rice 300, gas 200"); Tamil verbs come at the end.
        ahead = next((k for k in kinds[i:] if k), None) if tamil else None
        kind = kinds[i] or ahead or kind or "expense"
        # "sold 3 blouses, thread 80": a name followed by one number is a purchase, not a sale.
        if not kinds[i] and not ahead and kind != "expense" and not re.match(r"\s*₹?[\d]", c):
            kind = "expense"
        qty, money, unit = None, [], None
        ns = numbers(c)
        for v, a, b in ns:
            before, after = c[max(0, a - 6):a + 1].lower(), c[b:b + 14].lower()
            u = re.match(rf"\s*({UNITS})", after)
            rupee = "₹" in before or "rs" in before or re.match(r"\s*(rs|rupee|ரூபா)", after) or re.search(r"(for|at|@)\s*₹?$", before.rstrip("0123456789"))
            if u and qty is None:
                qty, unit = v, u[1]
            elif rupee or qty is not None or (kind == "expense" and len(ns) == 1):
                money.append(v)
            else:
                qty = v
        words = re.sub(rf"\b({UNITS})\b|₹|[\d,.@:]+", " ", c, flags=re.I)
        for _, a, b in ns:
            words = words.replace(c[a:b], " ")
        words = [w for w in re.split(r"[^A-Za-z\u0B80-\u0BFF]+", words.lower()) if w and w not in STOP
                 and not any(w.startswith(v) for v in SOLD + SPENT + WASTE) and not re.fullmatch(UNITS, w)]
        item = SAME.get(words[0], words[0]) if words else ("sales" if kind == "sale" else "other")
        amount, each = (money[0] if money else None), None
        if kind == "sale" and qty and amount is not None and not (item == "sales"):
            if re.search(r"\bat\b|@|\beach\b|\bper\b|வீதம்", c.lower()) or (qty > 1 and amount < qty * 5):
                each, amount = amount, amount * qty
            else:
                each = amount / qty
        elif kind == "sale" and amount is None and item == "sales":
            amount, qty = qty, None
        elif kind == "sale" and amount is None and item in prices:
            each, amount = prices[item], prices[item] * (qty or 1)
        if kind == "waste":
            amount = 0
        out.append({"kind": kind, "item": item, "qty": qty, "amount": amount, "each": each, "unit": unit})
    return out


def doubts(entries, prices, past):
    """Entries at least 4 times away from this founder's own usual figure."""
    out = []
    for e in entries:
        if e["kind"] == "sale" and e["each"] and prices.get(e["item"]):
            r = e["each"] / prices[e["item"]]
            if r >= 4 or r <= 0.25:
                out.append((e, prices[e["item"]] * (e["qty"] or 1)))
        if e["kind"] == "expense" and e["amount"]:
            old = [x["amount"] for x in past if x["kind"] == "expense" and x["item"] == e["item"]]
            if len(old) >= 3 and (e["amount"] >= 5 * median(old) or e["amount"] * 5 <= median(old)):
                out.append((e, median(old)))
    return out


def totals(rows):
    s = sum(r["amount"] for r in rows if r["kind"] == "sale")
    x = sum(r["amount"] for r in rows if r["kind"] == "expense")
    return {"sales": s, "spent": x, "profit": s - x}


def week(fid, profile, today=None):
    today = today or date.today()
    rows = store.ledger(fid)
    span = lambda a, b: [r for r in rows if today - timedelta(a) < date.fromisoformat(r["day"]) <= today - timedelta(b)]
    this, last = span(7, 0), span(14, 7)
    items = defaultdict(lambda: [0, 0])
    for r in this:
        if r["kind"] == "sale":
            items[r["item"]][0] += r["qty"] or 0
            items[r["item"]][1] += r["amount"]
    costs = profile.get("costs", {})
    per = [{"item": k, "qty": q, "sales": a, "profit": a - q * costs[k] if k in costs and q else None} for k, (q, a) in items.items()]
    waste = sum((r["qty"] or 0) * costs.get(r["item"], 0) for r in this if r["kind"] == "waste")
    t, l = totals(this), totals(last)
    full = len({r["day"] for r in last}) >= 3 and len({r["day"] for r in this}) >= 3
    return {**t, "before": l if last else None, "items": sorted(per, key=lambda x: -x["sales"]), "waste": waste,
            "days": len({r["day"] for r in this}), "falling": bool(full and l["profit"] > 0 and t["profit"] < 0.75 * l["profit"]),
            "demo": any(r["demo"] for r in this)}


def months(fid):
    by = defaultdict(list)
    for r in store.ledger(fid):
        by[r["day"][:7]].append(r)
    return [{"month": m, "days": len({r["day"] for r in rs}), **totals(rs)} for m, rs in sorted(by.items())]


def record_days(fid):
    return len({r["day"] for r in store.ledger(fid)})


def yearly_sales(fid):
    """Last 90 days projected to a year; 0 until there are 30 recorded days."""
    since = (date.today() - timedelta(90)).isoformat()
    rows = [r for r in store.ledger(fid) if r["day"] > since and r["kind"] == "sale"]
    days = {r["day"] for r in rows}
    if len(days) < 30:
        return 0
    span = (date.today() - date.fromisoformat(min(days))).days + 1
    return sum(r["amount"] for r in rows) / span * 365
