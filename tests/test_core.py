from datetime import date, timedelta
from types import SimpleNamespace
import pytest
from anubhav import advice, bot, ledger, store
from anubhav.claude_layer import Fact, Reason, StoryFacts, extract_with_claude, keep_grounded
from anubhav.extract import check, extract, numbers, scrub

val = lambda r: {k: v["value"] for k, v in r.items()}
text = lambda ms: "\n".join(m["text"] for m in ms)


@pytest.mark.parametrize("t,want", [("₹35,000", 35000), ("1.5 lakh", 150000), ("forty five thousand", 45000), ("35k", 35000), ("ஐந்து ஆயிரம்", 5000), ("2 லட்சம்", 200000), ("5,000.", 5000)])
def test_numbers(t, want):
    assert numbers(t)[0][0] == want


def test_submission_story():
    r = val(extract("I started a tiffin service near the new bus stand with a ₹35,000 MUDRA loan. At first I got 50 orders a day. Then two more tiffin shops opened. I kept cooking the same amount and threw food away. My rent went from ₹5,000 to ₹7,500. I closed after eleven months."))
    assert (r["capital"], r["funding"], r["rent_start"], r["rent_end"], r["orders_per_day"], r["outcome"], r["months"]) == (35000, "MUDRA", 5000, 7500, 50, "closed", 11)
    assert set(r["reasons"]) == {"competition", "wastage", "rent rise"}


def test_evidence_is_quoted():
    for s in store.stories():
        for f in s["record"].values():
            assert f["evidence"] in s["text"]


def test_ten_times_slip_is_questioned():
    d = check(extract("I closed my tiffin shop. My rent went from 5,000 to 75,000."))
    assert any(x["field"] == "rent_end" and x["suggest"] == 7500 for x in d)


def test_scrub():
    s = scrub("My name is Lakshmi Devi, call 98765 43210 or a@b.in, id 1234 5678 9012")
    for bad in ("Lakshmi", "98765", "a@b.in", "1234"): assert bad not in s
    assert scrub("rent 5,000 and capital 35,000") == "rent 5,000 and capital 35,000"


def test_break_even_by_hand():
    p = advice.unit_plan({"sector": "tiffin", "price": 60, "unit_cost": 40, "rent": 5200})
    assert p["cover"] == 10 and p["earn"] == 30      # 5200/20/26 = 10; 15200/20/26 = 29.2 -> 30
    assert advice.unit_plan({"sector": "tiffin", "price": 40, "unit_cost": 40, "rent": 1}) is None


def test_emi_by_hand():
    assert advice.emi(100000) == 3322                 # standard formula, 12%, 36 months


@pytest.mark.parametrize("need,kind", [(50000, "Shishu"), (50001, "Kishor"), (500001, "Tarun category"), (1000001, "Tarun Plus")])
def test_mudra_bands(need, kind):
    m = advice.money({"sector": "tiffin", "need": need, "savings": 0})
    assert kind in next(s for s in m["schemes"] if s["id"] == "mudra")["why"]["en"]


def test_scheme_rules():
    ids = lambda **p: {s["id"] for s in advice.money({"sector": "tiffin", "savings": 0, **p})["schemes"]}
    assert "standup" in ids(need=1500000, woman=True) and "standup" not in ids(need=1500000)
    assert "twees" not in ids(need=50000, woman=False) and "shg" in ids(need=50000, shg=True)
    assert not ids(need=5000, savings=9000)


def test_evidence_ring_and_counts():
    assert advice.evidence("tiffin", "Fairlands")["ring"] == "area"
    e = advice.evidence("tiffin", "Gugai")
    assert e["ring"] == "town" and e["n"] == e["running"] + e["closed"] == 14


def test_places_ranked():
    rows = advice.places("tiffin")["rows"]
    assert len(rows) == 10 and rows == sorted(rows, key=lambda r: -r["score"]) and all(0 <= r["score"] <= 100 for r in rows)


@pytest.mark.parametrize("t,want", [
    ("sold 40 meals at 60, bought 5 kg rice 300, gas 200", [("sale", "meal", 2400), ("expense", "rice", 300), ("expense", "gas", 200)]),
    ("stitched 3 blouses at 200 each. thread 80", [("sale", "blouse", 600), ("expense", "thread", 80)]),
    ("sold 40 meals for 2,400 and wasted 6 meals", [("sale", "meal", 2400), ("waste", "meal", 0)]),
    ("இன்று 40 சாப்பாடு 60 ரூபாய்க்கு விற்றேன், 5 கிலோ அரிசி 300 ரூபாய், கேஸ் 200 ரூபாய் வாங்கினேன்", [("sale", "meal", 2400), ("expense", "rice", 300), ("expense", "gas", 200)]),
])
def test_daily_note(t, want):
    assert [(e["kind"], e["item"], e["amount"]) for e in ledger.parse(t)] == want


def test_falling_profit_warns(meena):
    today = date.today()
    for i in range(14):
        store.add_entries("meena", (today - timedelta(i)).isoformat(), [{"kind": "sale", "item": "meal", "qty": 10, "amount": 500 if i < 7 else 1500}], "x")
    out = meena("this week")
    assert "Warning" in text(out) and out[0]["stories"]


def test_missing_price_then_wrong_price(meena):
    assert "What price" in text(meena("sold 40 meals, gas 200"))
    assert "₹2,200" in text(meena("60"))
    assert "usually" in text(meena("sold 40 meals at 600"))
    meena("no")
    assert ledger.totals(store.ledger("meena"))["sales"] == 2400
    meena("undo")
    assert store.ledger("meena") == []


def test_gst_needs_real_sales(meena):
    assert ledger.yearly_sales("meena") == 0
    for i in range(80):
        store.add_entries("meena", (date.today() - timedelta(i)).isoformat(), [{"kind": "sale", "item": "meal", "qty": 100, "amount": 6000}], "x")
    assert "GST [NOW]" in text(meena("register"))


def test_unknown_business_is_not_guessed():
    for l in ("hi", "English"): bot.reply("z", l)
    assert "won't guess" in text(bot.reply("z", "I want to open a gold mine"))


def test_unclear_answer_keeps_asking(meena):
    out = bot.reply("q", "hi"); bot.reply("q", "English"); bot.reply("q", "tiffin"); bot.reply("q", "Fairlands")
    assert "didn't catch" in text(bot.reply("q", "hmm"))
    assert "very high" in text(bot.reply("q", "90 lakh"))


def test_tamil_journey():
    out = []
    for l in ("வணக்கம்", "டிபன் கடை", "அம்மாபேட்டை", "20,000 ரூபாய்", "ஆம்", "ஆம்", "தவிர்", "யோசனை சரியா"):
        out = bot.reply("t", l)
    assert "அனுபவங்கள்" in text(out) and store.load("t")[0]["shg"] is True
    for l in ("பணம்", "எங்கே தொடங்க", "பதிவு", "40 சாப்பாடு 60 ரூபாய்க்கு விற்றேன்", "இந்த வாரம்"):
        ms = bot.reply("t", l)
        assert ms and all(any("\u0b80" <= c <= "\u0bff" for c in m["text"]) for m in ms)


def test_every_offered_chip_is_understood(meena):
    """Follow every button from the main steps; none may dead-end."""
    seen, todo = set(), ["steps"]
    while todo:
        t = todo.pop()
        if t in seen or len(seen) > 60: continue
        seen.add(t)
        meena("steps")
        out = meena(t)
        assert "didn't catch" not in text(out) and "not sure what" not in text(out), t
        if t not in ("talk to a mentor", "load practice days", "loan file") and not t.isdigit():
            todo += [c["send"] for m in out for c in m.get("chips", []) if c["send"] not in ("yes", "no", "undo")]
    assert {"money", "register", "where should I start", "bank interview"} <= seen


def test_mentor_call(meena):
    c = meena("talk to a mentor")[0]["chips"][0]["send"]
    slot = meena(c)[0]["chips"][0]["send"]
    meena(slot, "How did you find customers? my number is 9876543210")
    call = store.calls("meena")[0]
    assert "[phone]" in call["question"] and call["status"] == "requested"
    assert not store.move_call(call["id"], "done") and store.move_call(call["id"], "confirmed")
    assert "confirmed" in text(meena("talk to a mentor"))
    store.move_call(call["id"], "done"); meena("talk to a mentor", "5")
    assert store.calls("meena")[0]["rating"] == 5


def test_closing_teaches_the_next(meena):
    before = advice.evidence("tiffin", "Gugai")["closed"]
    meena("I closed my shop", "8 months in Gugai", "30000 and 4000", "too much food was wasted", "cook less", "yes")
    p = store.stories("pending")[0]
    assert p["area"] == "Gugai" and p["months"] == 8 and p["capital"] == 30000 and p["rent_start"] == 4000
    assert advice.evidence("tiffin", "Gugai")["closed"] == before       # not until a person approves
    store.set_story_status(p["id"], "approved")
    assert advice.evidence("tiffin", "Gugai")["closed"] == before + 1


def test_forget(meena):
    meena("sold 10 meals at 60", "delete my data", "yes")
    assert store.load("meena") == (None, None) and store.ledger("meena") == [] and store.history("meena") == []


# --- Claude layer, with a stand-in client (no network)
STORY = "I ran a tiffin shop in Gugai. Rent was 4,000. I closed after 5 months."
def fake(parsed, stop="end_turn"):
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=lambda **k: SimpleNamespace(stop_reason=stop, parsed_output=parsed))))

def test_claude_invented_quotes_are_dropped():
    p = StoryFacts(facts=[Fact(field="rent_start", value="4,000", evidence="Rent was 4,000."), Fact(field="capital", value="90000", evidence="I invested 90,000.")], reasons=[Reason(reason="wastage", evidence="food was wasted")])
    assert val(extract_with_claude(STORY, fake(p))) == {"rent_start": 4000}

def test_claude_refusal_falls_back():
    assert extract_with_claude(STORY, fake(None, "refusal")) is None and extract_with_claude(STORY) is None
