"""Turn a spoken story (Tamil, English or mixed) into a structured record.

Every extracted fact carries the exact words it came from ("evidence"), so a person can
check it. Money is range-checked, because one speech-recognition slip (5,000 -> 50,000)
would otherwise become confident bad advice.

Two extractors share one schema: offline rules (always available) and Claude (optional).
"""
import math
import re

from .catalog import SECTORS, find, hits  # noqa: F401  (SECTORS is re-exported)

AREAS = {
    "New Bus Stand": ["new bus stand", "புதிய பேருந்து", "புது பஸ்", "நியூ பஸ்"],
    "Fairlands": ["fairlands", "ஃபேர்லேண்ட்ஸ்", "பேர்லேண்ட்ஸ்"],
    "Hasthampatti": ["hasthampatti", "asthampatti", "அஸ்தம்பட்டி", "ஹஸ்தம்பட்டி"],
    "Ammapet": ["ammapet", "அம்மாபேட்டை"],
    "Suramangalam": ["suramangalam", "சூரமங்கல"],
    "Gugai": ["gugai", "குகை"],
    "Shevapet": ["shevapet", "செவ்வாய்ப்பேட்டை", "செவ்வாபேட்டை"],
    "Alagapuram": ["alagapuram", "அழகாபுர"],
    "Kondalampatti": ["kondalampatti", "கொண்டலாம்பட்டி"],
    "Swarnapuri": ["swarnapuri", "ஸ்வர்ணபுரி", "சுவர்ணபுரி"],
}
REASONS = {
    "wastage": ["wast", "threw", "thrown", "leftover", "left over", "வீணா", "மீந்து", "மிச்ச", "கொட்ட"],
    "rent rise": ["rent went", "rent rose", "rent increas", "raised the rent", "rent doubled", "rent hike",
                  "வாடகை உயர்", "வாடகையை உயர்", "வாடகை ஏற", "வாடகையை ஏற்"],
    "competition": ["more tiffin", "more shops opened", "competit", "new shops opened", "shops opened", "another shop", "போட்டி",
                    "கடைகள் வந்த", "கடை வந்த", "கடைகள் திறந்த"],
    "credit given": ["did not pay", "didn't pay", "never paid", "pay later", "unpaid",
                     "கடன் சொல்லி", "பணம் தரவில்லை", "பாக்கி"],
    "costly borrowing": ["moneylender", "money lender", "daily interest", "high interest", "வட்டிக்கு", "கந்துவட்டி"],
    "late delivery": ["late deliver", "delivered late", "missed the date", "not on time", "தாமத", "நேரத்துக்கு கொடுக்க"],
    "input prices": ["gas price", "oil price", "vegetable price", "feed price", "price went up", "prices went up", "thread price",
                     "விலை உயர்", "விலை ஏற"],
    "health or family": ["fell sick", "fell ill", "health", "my mother was ill", "family problem", "உடம்பு சரியில்ல", "உடல்நல"],
    "seasonal demand": ["holidays", "off season", "exam leave", "vacation", "after diwali", "விடுமுறை", "சீசன்"],
}
CLOSED = ["closed", "shut down", "shut the", "had to stop", "gave up", "wound up", "close pann", "moodit", "மூடி", "மூடவேண்டி", "நிறுத்திவிட்ட", "நிறுத்திட்ட"]
RUNNING = ["still running", "still open", "running well", "even today", "now i have", "continues",
           "இன்றும் நட", "இப்போதும் நட", "இன்னும் நட", "நடத்தி வருகிற", "நடத்துகிற"]
NOT_CLOSED = ["almost closed", "nearly closed", "never closed", "did not close", "didn't close", "not closed", "மூடவில்லை"]

# What one amount can plausibly be for a micro business. Outside -> ask the speaker.
LIMITS = {"capital": (2000, 2000000), "rent_start": (300, 40000), "rent_end": (300, 40000),
          "price": (5, 20000), "unit_cost": (2, 15000), "orders_per_day": (1, 1000), "months": (1, 600)}
FIELDS = ["sector", "area", "capital", "funding", "rent_start", "rent_end", "price", "unit_cost",
          "orders_per_day", "outcome", "months", "reasons", "lesson"]

_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "eighteen": 18, "twenty": 20, "thirty": 30,
          "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
          "ஒரு": 1, "ஒன்று": 1, "இரண்டு": 2, "ரெண்டு": 2, "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4,
          "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10, "பதினொரு": 11,
          "பன்னிரண்டு": 12, "பதினைந்து": 15, "இருபது": 20, "முப்பது": 30, "நாற்பது": 40, "ஐம்பது": 50, "அறுபது": 60}
_SCALE = {"thousand": 1000, "k": 1000, "lakh": 100000, "lakhs": 100000, "hundred": 100,
          "ஆயிரம்": 1000, "ஆயிரத்து": 1000, "லட்சம்": 100000, "இலட்சம்": 100000, "நூறு": 100}
_w = "|".join(sorted(_WORDS, key=len, reverse=True))
_s = "|".join(sorted(_SCALE, key=len, reverse=True))
# \w does not cover Tamil vowel signs, so Tamil edges are checked with an explicit class.
_L, _R = r"(?<![A-Za-z\u0B80-\u0BFF\d.,])", r"(?![A-Za-z\u0B80-\u0BFF])"
NUM = re.compile(rf"{_L}(?:₹|rs\.?\s*)?(?:(\d[\d,]*(?:\.\d+)?)\s*({_s})?|((?:{_w})(?:[ -](?:{_w}))?)\s*({_s})?){_R}", re.I)


def numbers(text):
    """[(value, start, end)] for digits, '35 thousand', 'forty five', 'ஐந்து ஆயிரம்'."""
    out = []
    for m in NUM.finditer(text):
        if m[1]:
            v = float(m[1].replace(",", ""))
            scale = m[2]
        else:
            parts = [_WORDS[p.lower()] for p in re.split(r"[ -]", m[3])]
            v = parts[0] + parts[1] if len(parts) == 2 and parts[0] >= 20 > parts[1] else parts[-1]
            scale = m[4]
        v *= _SCALE.get((scale or "").lower(), 1)
        out.append((int(v) if v == int(v) else v, m.start(), m.end()))
    return out


def sentences(text):
    pos = 0
    for part in re.split(r"(?<=[.!?\n])\s+", text):
        start = text.index(part, pos)
        pos = start + len(part)
        if part.strip():
            yield part, start


def has(text, words):
    low = text.lower()
    return next((w for w in words if w in low), None)


def _near(clause, anchors, unit=None, after=False):
    """Number closest to an anchor word inside one clause; after=True prefers one that follows it."""
    low, best = clause.lower(), None
    for a in anchors:
        for m in re.finditer(re.escape(a), low):
            for v, s, e in numbers(clause):
                d = s - m.end() if s >= m.end() else m.start() - e + (1000 if after else 0)
                if unit and not unit(clause[e:e + 14].lower(), clause[max(0, s - 3):s + 1]):
                    continue
                if best is None or d < best[0]:
                    best = (d, v)
    return best and best[1]


_time = re.compile(r"^\s*-?(months?|years?|days?|weeks?|மாத|வருட|ஆண்டு|நாள்|நாட்)", re.I)
_count = re.compile(r"^\s*(orders?|meals?|plates?|blouses?|pieces?|tiffins?|customers?|phones?|parcels?|cups?|glasses|packets?|jobs?|cans?|trips?|students?|litres?|birds?|bags?|pairs?|plants?|பாக்கெட்|ஆர்டர்|சாப்பாடு|பிளவுஸ்|பேர்|பார்சல்)", re.I)


def _money(after, before):
    return not _time.match(after) and not _count.match(after)


def extract(text):
    """Offline extraction. Returns {field: {"value":…, "evidence":…}}."""
    rec = {}

    def put(field, value, ev):
        if value is not None and field not in rec:
            rec[field] = {"value": value, "evidence": ev.strip()}

    for name, words in AREAS.items():
        for s, _ in sentences(text):
            if has(s, words):
                put("area", name, s)
    top = find(text)
    if top:
        put("sector", top, next((s for s, _ in sentences(text) if top in hits(s)), text))

    reasons, closed_at, running_at = [], None, None
    for s, _ in sentences(text):
        low = s.lower()
        nums = numbers(s)
        if re.search(r"mudra|முத்ரா", low):
            put("funding", "MUDRA", s)
        elif re.search(r"self.help|\bshg\b|மகளிர் குழு|சுய உதவி", low):
            put("funding", "SHG", s)
        elif has(s, REASONS["costly borrowing"]):
            put("funding", "moneylender", s)
        elif re.search(r"savings|my own money|சேமிப்ப?|சொந்த பணம்", low):
            put("funding", "own savings", s)

        if has(s, ["rent", "வாடகை"]):
            m = [(v, a, b) for v, a, b in nums if _money(s[b:b + 14], "") and v >= 100]
            anchor = min((low.find(w) for w in ("rent", "வாடகை") if w in low))
            pair = re.search(r"from.*\bto\b|became|இருந்து|ஆனது|ஆகி", low)
            if len(m) >= 2 and pair:
                near = sorted(m, key=lambda x: abs(x[1] - anchor))[:2]
                a, b = (x[0] for x in sorted(near, key=lambda x: x[1]))
                put("rent_start", a, s)
                put("rent_end", b, s)
                if b > 1.15 * a and "rent rise" not in reasons:
                    reasons.append("rent rise")
                    rec.setdefault("reasons", {"value": reasons, "evidence": s.strip()})
            elif m:
                v = min(m, key=lambda x: abs(x[1] - anchor))[0]
                if has(s, REASONS["rent rise"]) and "rent_start" in rec:
                    put("rent_end", v, s)
                elif has(s, REASONS["rent rise"]):
                    put("rent_end", v, s)
                else:
                    put("rent_start", v, s)
        said_rent = has(s, ["rent", "வாடகை"])
        cut = low.find(said_rent) if said_rent else len(s)  # "invested 35,000, rent 1,800"
        cap = _near(s[:cut], ["started", "opened a ", "opened my ", "invest", "loan", "capital", "savings", "spent", "borrowed", "put in", "lender", "advance and",
                              "முதலீடு", "கடன்", "சேமிப்", "தொடங்கி", "ஆரம்பி", "செலவு செய்", "வட்டிக்கு"], _money)
        if cap and cap >= 1000:
            put("capital", cap, s)

        cost = re.search(r"(costs? me|cost of|cost per|cost to make|செலவு ஆ|அடக்க)", low)
        if cost:
            put("unit_cost", _near(s, [cost[1]], _money, after=True), s)
        pr = re.search(r"(charge[ds]?|sold|sell|price was|priced|விலை|விற்)", low)
        if pr and not has(s, REASONS["input prices"]):
            v = _near(s, [pr[1]], _money, after=True)
            if v and v < 20000:
                put("price", v, s)
        if re.search(r"a day|per day|every day|daily|each day|ஒரு நாள|தினமும்|நாளைக்கு|நாளுக்கு", low):
            for v, a, b in nums:
                if _count.match(s[b:]):
                    put("orders_per_day", v, s)
                    break

        for r, words in REASONS.items():
            if has(s, words) and r not in reasons:
                reasons.append(r)
                rec.setdefault("reasons", {"value": reasons, "evidence": s.strip()})
        if has(s, CLOSED) and not has(s, NOT_CLOSED) and not re.search(r"(other|another|neighbou?r|மற்ற|பக்கத்து)[^.]*(clos|shut|மூடி)", low):
            closed_at = s
        if has(s, RUNNING):
            running_at = s
        for v, a, b in nums:
            t = _time.match(s[b:])
            if t and (has(s, CLOSED) or has(s, RUNNING) or re.search(r"\b(for|since|after)\b|நட", low)):
                u = t[1].lower()
                put("months", v * 12 if u.startswith(("year", "வருட", "ஆண்")) else v if u.startswith(("month", "மாத")) else None, s)
        les = re.search(r"(lesson|my advice|i learnt|i learned|i should have|tell others|கற்றுக்கொண்ட|என் அறிவுரை|பாடம்)", low)
        if les:
            put("lesson", re.sub(r"^(my advice|the lesson|lesson|என் அறிவுரை|பாடம்)\s*(is|was)?\s*[:,\-]?\s*", "", s.strip(), flags=re.I), s)

    # "closed" wins over an earlier "running", unless running comes later in the story.
    if closed_at and not (running_at and text.index(running_at) > text.index(closed_at)):
        put("outcome", "closed", closed_at)
    elif running_at:
        put("outcome", "running", running_at)
    return rec


def check(rec, usual=None):
    """Doubts to put back to the speaker: [{"field", "value", "problem", "suggest"}].

    usual: {field: median of the same business in the library}. Five times off is a question, not an error."""
    out = []
    val = lambda f: rec.get(f, {}).get("value")
    for f, (lo, hi) in LIMITS.items():
        v = val(f)
        if v is not None and not lo <= v <= hi:
            fits = [v * k for k in (0.1, 10, 0.01, 100, 0.001) if lo <= v * k <= hi]
            mid = (usual or {}).get(f)
            guess = min(fits, key=lambda x: abs(math.log(x / mid))) if fits and mid else next(iter(fits), None)
            out.append({"field": f, "value": v, "problem": "outside the usual range", "suggest": guess})
    for f, mid in (usual or {}).items():
        v = val(f)
        if v and not any(d["field"] == f for d in out) and not mid / 5 < v < mid * 5:
            out.append({"field": f, "value": v, "problem": f"is far from the usual {mid:,} or so", "suggest": v / 10 if v > mid else v * 10})
    a, b = val("rent_start"), val("rent_end")
    if a and b and not any(d["field"].startswith("rent") for d in out) and (b / a >= 4 or a / b >= 4):
        out.append({"field": "rent_end", "value": b, "problem": "changes more than 4 times",
                    "suggest": b / 10 if b > a else b * 10})
    p, c = val("price"), val("unit_cost")
    if p and c and c > p:
        out.append({"field": "unit_cost", "value": c, "problem": "cost is higher than the price", "suggest": None})
    for f in ("sector", "outcome"):
        if val(f) is None:
            out.append({"field": f, "value": None, "problem": "not said in the story", "suggest": None})
    for d in out:
        if isinstance(d["suggest"], float) and d["suggest"].is_integer():
            d["suggest"] = int(d["suggest"])
    return out


PII = [(re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)"), "[phone]"),
       (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
       (re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"), "[id number]"),
       (re.compile(r"((?:my name is|i am called|this is)\s+)[A-Z][a-z]+(?:\s[A-Z][a-z]+)?", re.I), r"\1[name]"),
       (re.compile(r"(என் பெயர்\s+)[\u0B80-\u0BFF]+"), r"\1[name]")]


def scrub(text):
    """Remove phone numbers, e-mails, ID numbers and self-introduced names before storing.
    Other people's names can slip through, so a person still reviews each story."""
    for rx, rep in PII:
        text = rx.sub(rep, text)
    return text
