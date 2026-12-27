"""The businesses Anubhav knows by name, from data/businesses.json. A business outside the list still works: every
helper here falls back to general figures or to None, and the founder's own numbers fill the gap."""
import json
import re
from pathlib import Path

_DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "businesses.json").read_text(encoding="utf-8"))
KINDS, ALL = _DATA["kinds"], {b["id"]: b for b in _DATA["businesses"]}
SECTORS = {k: b["words"] for k, b in ALL.items()}
WEAK = {"food", "meal", "cooking", "sweets", "milk", "tea", "event", "silver", "garden", "plants", "craft", "egg", "stage", "hotel", "cleaning", "vegetables", "vegetable", "teaching",
        "சாப்பாடு", "உணவு", "சமையல்", "பால்", "வெள்ளி", "விழா", "செடி", "காய்கறி", "மேடை", "ஹோட்டல்"}  # also said in passing about other businesses


def _rx(w):
    return re.compile(re.escape(w) if w[0] > "z" else rf"(?<![a-z]){re.escape(w)}(?:e?s|ing|e[dr]s?|ors?)?(?![a-z])")


_RX = {k: [(w, _rx(w)) for w in ws] for k, ws in SECTORS.items()}


OTHER = re.compile(r"நகைச்சுவை|(?<![a-z])(?:aquariums?|ornamental|pets?|dogs?|cats?)(?![a-z])(?: (?:fish|food|items?|shop|store|clinic|grooming|care)(?![a-z]))*")  # pet and aquarium shops are not food shops


def hits(text):
    """{business: [(position, word)]} for every business word in the text; a longer name hides the shorter one inside it."""
    low, found = OTHER.sub(lambda m: " " * len(m[0]), text.lower()), []
    for k, ws in _RX.items():
        found += [(m.start(), m.end(), w, k) for w, rx in ws for m in rx.finditer(low)]
    found.sort(key=lambda f: (f[0] - f[1], f[0]))
    kept = []
    for f in found:
        if not any(f[0] < g[1] and g[0] < f[1] for g in kept):
            kept.append(f)
    out = {}
    for a, _, w, k in sorted(kept):
        out.setdefault(k, []).append((a, w))
    return out


def find(text):
    """The business a text is about, or None."""
    h = hits(text)
    return max(h, key=lambda k: (sum(0.5 if w in WEAK else 1 for _, w in h[k]), -h[k][0][0])) if h else None


def mentioned(text):
    """Businesses in the order they are named."""
    h = hits(text)
    return sorted(h, key=lambda k: h[k][0][0])


def get(sector):
    return ALL.get(sector, {})


def kind(sector):
    return get(sector).get("kind", "other")


def name(sector):
    b = get(sector)
    return (b["en"], b["ta"]) if b else (sector or "business", sector or "தொழில்")


def one(sector):
    return tuple(get(sector).get("one", ("order", "ஆர்டர்")))


def test(sector):
    return KINDS[kind(sector)]["test"]


def by_budget(money, n=5):
    """Businesses a founder could start with this much, the closest fit first."""
    fit = sorted((b for b in ALL.values() if b["capital"] <= money), key=lambda b: -b["capital"])
    return (fit or sorted(ALL.values(), key=lambda b: b["capital"]))[:n]
