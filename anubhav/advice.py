"""All founder-facing numbers are computed here, in plain code, from stories and stated inputs."""
import json
import math
from collections import Counter
from statistics import median

from . import catalog, store

DAYS = 26            # working days a month
TAKE_HOME = 10000    # monthly income target used for the second break-even figure
PRIOR = 4            # pull small samples towards the overall rate (shrinkage strength)
LOAN_RATE, LOAN_MONTHS = 0.12, 36   # assumption, shown to the founder
FEW = 5

SCHEMES = json.loads((store.ROOT / "data" / "schemes.json").read_text(encoding="utf-8"))
URL = {s["id"]: s["url"] for s in SCHEMES["schemes"]}


def survival(items):
    """Shrunk share still running: used only to rank areas, never shown as a probability."""
    known = [s for s in items if s.get("outcome")]
    everything = [s for s in store.stories() if s.get("outcome")]
    base = sum(s["outcome"] == "running" for s in everything) / len(everything) if everything else 0.5
    return (sum(s["outcome"] == "running" for s in known) + PRIOR * base) / (len(known) + PRIOR)


def evidence(sector, area=None):
    """Nearest stories first: same area, else whole town. Says which ring was used."""
    town = store.stories(sector=sector)
    here = [s for s in town if s.get("area") == area] if area else []
    items, ring = (here, "area") if len(here) >= 3 else (town, "town")
    closed = [s for s in items if s.get("outcome") == "closed"]
    running = [s for s in items if s.get("outcome") == "running"]
    return {"ring": ring, "items": items, "n": len(items), "running": len(running), "closed": len(closed),
            "reasons": Counter(r for s in closed for r in s.get("reasons", [])).most_common(),
            "few": len(items) < FEW, "demo": any(s["origin"] == "demo" for s in items)}


def typical(sector, field, area=None):
    """Median over stories, preferring same area and businesses still running. Without stories, the rough figure from
    data/businesses.json; its list of story ids is then empty, so the caller can say it is only an estimate."""
    all_ = [s for s in store.stories(sector=sector) if s.get(field)]
    for pool in ([s for s in all_ if s.get("area") == area and area], [s for s in all_ if s.get("outcome") == "running"], all_):
        if pool:
            return round(median(s[field] for s in pool)), [s["id"] for s in pool]
    return catalog.get(sector).get(field), []


def usual(sector):
    """Medians used to question odd amounts; from 5 or more stories, else the rough planning figure."""
    out = {}
    for f in ("capital", "rent_start", "rent_end", "price", "unit_cost"):
        both = ("rent_start", "rent_end") if f.startswith("rent") else (f,)
        vals = [s[k] for s in store.stories(sector=sector) for k in both if s.get(k)]
        if len(vals) >= 5:
            out[f] = round(median(vals))
        elif catalog.get(sector).get("rent_start" if f == "rent_end" else f):
            out[f] = catalog.get(sector)["rent_start" if f == "rent_end" else f]
    return out


def unit_plan(p):
    """Break-even orders a day. Founder's own figures beat story medians."""
    sector, area = p["sector"], p.get("area")
    price, ids1 = (p["price"], []) if p.get("price") else typical(sector, "price")
    cost, ids2 = (p["unit_cost"], []) if p.get("unit_cost") else typical(sector, "unit_cost")
    if p.get("home"):
        rent, ids3 = 0, []
    elif p.get("rent"):
        rent, ids3 = p["rent"], []
    else:
        rent, ids3 = typical(sector, "rent_start", area)
        if rent is None:  # a business we know nothing about: what others pay in this area
            near = [s["rent_start"] for s in store.stories() if s.get("rent_start") and (not area or s.get("area") == area)]
            rent = round(median(near)) if near else None
    if not price or not cost or rent is None or price <= cost:
        return None
    margin = price - cost
    return {"price": price, "cost": cost, "rent": rent, "margin": margin,
            "cover": math.ceil(rent / margin / DAYS), "earn": math.ceil((rent + TAKE_HOME) / margin / DAYS),
            "earn_month": math.ceil((rent + TAKE_HOME) / margin), "cover_month": math.ceil(rent / margin),
            "rough": bool((not p.get("price") and not ids1) or (not p.get("unit_cost") and not ids2) or (rent and not p.get("rent") and not ids3)),
            "typical": typical(sector, "orders_per_day")[0], "ids": sorted({*ids1, *ids2, *ids3})}


# --- place
WEIGHTS = {"customers": 0.35, "rivals": 0.2, "rent": 0.2, "past": 0.25}


def area_data():
    f = store.ROOT / "data" / "areas.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"areas": [], "source": None}


def places(sector):
    """Rank areas. Missing rent counts as average, and is reported as unknown."""
    data = area_data()
    weights = catalog.get(sector).get("demand") or catalog.KINDS["other"]["demand"]
    rows = []
    for a in data["areas"]:
        c = a["counts"]
        st = [s for s in store.stories(sector=sector) if s.get("area") == a["name"]]
        rents = [s.get("rent_end") or s.get("rent_start") for s in store.stories() if s.get("area") == a["name"]]
        rents = [r for r in rents if r]
        rows.append({"name": a["name"], "lat": a["lat"], "lon": a["lon"], "counts": c,
                     "demand": round(sum(math.log1p(c.get(k, 0)) * w for k, w in weights.items()), 3),
                     "rivals": c.get(catalog.get(sector).get("rivals", ""), 0), "rent": round(median(rents)) if rents else None,
                     "past": survival(st), "running": sum(s.get("outcome") == "running" for s in st),
                     "closed": sum(s.get("outcome") == "closed" for s in st), "ids": [s["id"] for s in st]})

    def norm(key, flip=False):
        vals = [r[key] for r in rows if r[key] is not None]
        lo, hi = (min(vals), max(vals)) if vals else (0, 0)
        for r in rows:
            x = 0.5 if r[key] is None or hi == lo else (r[key] - lo) / (hi - lo)
            r.setdefault("parts", {})[{"demand": "customers"}.get(key, key)] = 1 - x if flip and r[key] is not None and hi != lo else x
    if rows:
        norm("demand"); norm("rivals", True); norm("rent", True); norm("past")
    for r in rows:
        r["score"] = round(100 * sum(WEIGHTS[k] * r["parts"][k] for k in WEIGHTS))
    rows.sort(key=lambda r: -r["score"])
    return {"rows": rows, "source": data.get("source"), "radius": data.get("radius_m"), "fetched": data.get("fetched")}


# --- money
def emi(amount):
    r = LOAN_RATE / 12
    return math.ceil(amount * r / (1 - (1 + r) ** -LOAN_MONTHS)) if amount > 0 else 0


def money(p):
    if p.get("need"):
        need, ids = p["need"], []
    else:
        need, ids = typical(p["sector"], "capital")
    if need is None:
        return None
    gap = max(0, need - (p.get("savings") or 0))
    out, woman, social = [], p.get("woman"), p.get("scst")
    if gap:
        if p.get("shg"):
            out.append(("shg", {"en": "Ask your group first. A group loan through your SHG is usually the simplest first step.",
                                "ta": "முதலில் உங்கள் குழுவில் கேளுங்கள். மகளிர் குழு கடன் பொதுவாக எளிதான முதல் படி."}))
        if gap <= 2000000:
            kind = "Shishu" if gap <= 50000 else "Kishor" if gap <= 500000 else "Tarun" if gap <= 1000000 else "Tarun Plus"
            limit = {"Shishu": "₹50,000", "Kishor": "₹5 lakh", "Tarun": "₹10 lakh", "Tarun Plus": "₹20 lakh"}[kind]
            extra = {"en": " Only for people who have already repaid a Tarun loan.", "ta": " தருண் கடனை ஏற்கனவே திருப்பிச் செலுத்தியவர்களுக்கு மட்டும்."} if kind == "Tarun Plus" else {"en": "", "ta": ""}
            out.append(("mudra", {"en": f"{kind} category, for loans up to {limit}." + extra["en"],
                                  "ta": f"{kind} பிரிவு, {limit} வரை கடன்." + extra["ta"]}))
        pct = (25, 35) if woman or social else (15, 25)
        out.append(("pmegp", {"en": f"For a new unit. Subsidy is {pct[0]}% of project cost in town, {pct[1]}% in a village. Your own share is {5 if woman or social else 10}%.",
                              "ta": f"புதிய தொழிலுக்கு. மானியம்: நகரத்தில் {pct[0]}%, கிராமத்தில் {pct[1]}%. உங்கள் பங்கு {5 if woman or social else 10}%."}))
        if woman:
            out.append(("twees", {"en": "Tamil Nadu scheme for women starting a new business. Ask the District Industries Centre for today's limits.",
                                  "ta": "புதிய தொழில் தொடங்கும் பெண்களுக்கான தமிழ்நாடு திட்டம். தற்போதைய வரம்பை மாவட்ட தொழில் மையத்தில் கேளுங்கள்."}))
        out.append(("uyegp", {"en": "Tamil Nadu scheme with age, income and schooling conditions. Ask the District Industries Centre if you qualify.",
                              "ta": "வயது, வருமானம், கல்வி நிபந்தனைகள் உள்ள தமிழ்நாடு திட்டம். தகுதி உண்டா என்று மாவட்ட தொழில் மையத்தில் கேளுங்கள்."}))
        if (woman or social) and 1000000 < gap <= 10000000:
            out.append(("standup", {"en": "Loans from ₹10 lakh to ₹1 crore for a first business by women or SC/ST founders.",
                                    "ta": "பெண்கள் அல்லது SC/ST தொழில்முனைவோரின் முதல் தொழிலுக்கு ₹10 லட்சம் முதல் ₹1 கோடி வரை."}))
    names = {s["id"]: s["name"] for s in SCHEMES["schemes"]}
    funded = [s for s in store.stories(sector=p["sector"]) if s.get("funding") in ("MUDRA", "SHG")]
    return {"need": need, "rough": not p.get("need") and not ids, "own": p.get("savings") or 0, "gap": gap, "emi": emi(gap), "ids": ids,
            "schemes": [{"id": i, "name": names[i], "why": w, "url": URL[i]} for i, w in out],
            "funded": Counter(s["funding"] for s in funded), "funded_ids": [s["id"] for s in funded]}


# --- registration
def registrations(p, yearly_sales=0):
    r = SCHEMES["registration"]
    sector, home = p["sector"], p.get("home")
    food = catalog.kind(sector) == "food" or sector in ("grocery", "vegetable shop", "water can supply")
    out = [{"id": "udyam", "name": "Udyam", "now": True, "url": r["udyam"],
            "why": {"en": "Free. Proves you are a registered business; banks ask for it.", "ta": "இலவசம். பதிவு செய்த தொழில் என்பதற்கான சான்று; வங்கிகள் கேட்கும்."},
            "docs": {"en": "Aadhaar, PAN if you have one, bank account number", "ta": "ஆதார், இருந்தால் PAN, வங்கிக் கணக்கு எண்"}}]
    if food:
        out.append({"id": "fssai", "name": "FSSAI", "now": True, "url": r["fssai"],
                    "why": {"en": "Needed for any food business, even from home. Basic registration covers sales up to ₹1.5 crore a year (rule from 1 April 2026).",
                            "ta": "வீட்டிலிருந்து செய்தாலும் உணவுத் தொழிலுக்கு அவசியம். ஆண்டுக்கு ₹1.5 கோடி விற்பனை வரை அடிப்படைப் பதிவு போதும் (1 ஏப்ரல் 2026 முதல்)."},
                    "docs": {"en": "Photo, ID proof, address proof of the kitchen", "ta": "புகைப்படம், அடையாளச் சான்று, சமையலறை முகவரிச் சான்று"}})
    elif sector in ("dairy", "poultry", "mushroom", "goat farming"):
        out.append({"id": "fssai", "name": "FSSAI", "now": False, "url": r["fssai"],
                    "why": {"en": "Selling raw produce from your own farm has different rules from packing or processing it. Ask the food safety office which applies to you.",
                            "ta": "சொந்தப் பண்ணைப் பொருளை அப்படியே விற்பதற்கும், பேக் செய்து விற்பதற்கும் விதிகள் வேறு. எது பொருந்தும் என்று உணவுப் பாதுகாப்பு அலுவலகத்தில் கேளுங்கள்."},
                    "docs": {"en": "Photo, ID proof, address proof of the farm", "ta": "புகைப்படம், அடையாளச் சான்று, பண்ணை முகவரிச் சான்று"}})
    permit = catalog.get(sector).get("permit")
    if permit:
        out.append({"id": "permit", "name": permit[0], "now": True, "url": None, "why": {"en": permit[1], "ta": permit[2]},
                    "docs": {"en": "Ask the office for its current list before you go", "ta": "செல்லும் முன் அலுவலகத்தில் தற்போதைய பட்டியலைக் கேளுங்கள்"}})
    if not home and catalog.kind(sector) != "farm" and sector not in ("taxi", "electrician"):
        out.append({"id": "trade", "name": "Trade licence", "now": True, "url": "https://www.salemcorporation.gov.in/",
                    "why": {"en": "For a shop inside the city. Ask Salem City Municipal Corporation whether your kind of shop needs one and what it costs.",
                            "ta": "நகர எல்லைக்குள் கடை என்றால். உங்கள் கடைக்குத் தேவையா, கட்டணம் எவ்வளவு என்று சேலம் மாநகராட்சியில் கேளுங்கள்."},
                    "docs": {"en": "Rent agreement, ID proof, photo of the shop", "ta": "வாடகை ஒப்பந்தம், அடையாளச் சான்று, கடையின் புகைப்படம்"}})
    limit = 2000000
    out.append({"id": "gst", "name": "GST", "now": yearly_sales >= limit, "soon": yearly_sales >= 0.8 * limit, "url": r["gst"],
                "why": {"en": "Needed once yearly sales cross ₹20 lakh for services (₹40 lakh if you only sell goods). Selling through delivery apps or to other states has separate rules.",
                        "ta": "சேவைத் தொழிலில் ஆண்டு விற்பனை ₹20 லட்சம் தாண்டினால் தேவை (பொருள் விற்பனை மட்டும் என்றால் ₹40 லட்சம்). டெலிவரி ஆப் அல்லது வெளிமாநில விற்பனைக்குத் தனி விதிகள்."},
                "docs": {"en": "PAN, address proof, bank details", "ta": "PAN, முகவரிச் சான்று, வங்கி விவரம்"}})
    return out
