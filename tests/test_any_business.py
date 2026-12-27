"""Any business, any question: nothing may crash or end in "I don't know"."""
import json, pathlib, re, sqlite3
import pytest
from anubhav import advice, bot, catalog, store, understand
from anubhav.answers import arithmetic, custom_name

text = lambda ms: "\n".join(m["text"] for m in ms)
ROOT = pathlib.Path(__file__).resolve().parent.parent
UNSEEN = [l.split("|", 1) for f in ("unseen_questions.txt", "unseen_questions_2.txt") for l in (ROOT / "eval" / f).read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
STEPS = ["check my idea", "how to start", "how much can I earn", "what should I buy", "what are the risks", "where should I start", "money", "register", "talk to a mentor", "steps", "daily accounts", "project report", "customer message"]


def founder(biz, lang="English", area="Gugai"):
    fid = f"{biz}-{lang}-{area}"
    for l in ("hi", lang, biz, area, "30000", "no", "yes", "skip"): out = bot.reply(fid, l)
    return fid, out


@pytest.mark.parametrize("lang", ["English", "தமிழ்"])
@pytest.mark.parametrize("biz", [*catalog.ALL, "pottery studio"])
def test_every_step_for_every_business(biz, lang):
    fid, _ = founder(biz, lang)
    assert store.load(fid)[0]["sector"] == biz
    for q in STEPS:
        out = bot.reply(fid, q)
        said = text(out)
        assert said and "None" not in said and "nan" not in said and "{" not in said, (q, said)
        if lang != "English":
            assert all(re.search(r"[\u0B80-\u0BFF]", m["text"]) for m in out), q


def test_every_document_for_every_business(client):
    for biz in ("goat farming", "photography", "medical shop", "pottery studio"):
        client.post("/api/chat", json={"text": "hi"}); client.post("/api/chat", json={"text": "English"})
        if client.get("/api/me").json["joined"]: client.post("/api/chat", json={"text": f"change my business to {biz}"})
        else:
            for t in (biz, "Gugai", "20000", "no", "yes", "skip"): client.post("/api/chat", json={"text": t})
        assert client.get("/api/me").json["profile"]["sector"] == biz
        assert client.get("/report").status_code == 200 and client.get("/csc").status_code == 200
        assert len(client.get("/api/places", query_string={"sector": biz}).json["rows"]) == 10


def test_unseen_questions_never_dead_end():
    fid, _ = founder("bakery")
    for _, q in UNSEEN:
        bot.reply(fid, "steps")
        out = bot.reply(fid, q)
        assert len(text(out)) > 40, q
        assert "didn't catch" not in text(out), q
        if "Did you mean" in text(out): assert len(out[-1]["chips"]) >= 3, q


def test_topic_model_on_unseen_questions():
    """A floor, so a change that makes it worse is noticed. Real scores: python eval/run_questions.py"""
    g = [(want, [k for k, _ in understand.guess(q)]) for want, q in UNSEEN]
    if (understand.MODEL / "model_quantized.onnx").exists():
        assert sum(k[0] == w for w, k in g) / len(g) > 0.6 and sum(w in k for w, k in g) / len(g) > 0.85


def test_works_without_the_language_model(monkeypatch, tmp_path):
    monkeypatch.setattr(understand, "MODEL", tmp_path)
    for f in (understand._net, understand.model, understand.guess): f.cache_clear()
    try:
        fid, _ = founder("salon")
        assert "Keep rent below" in text(bot.reply(fid, "how much rent can I afford"))
    finally:
        for f in (understand._net, understand.model, understand.guess): f.cache_clear()


def test_question_while_joining_is_answered_then_asked_again():
    for l in ("hi", "English", "bakery"): bot.reply("j", l)
    out = bot.reply("j", "what is the EMI for 50000?")
    assert "₹1,661" in text(out) and "Which area" in out[-1]["text"]
    assert "area" not in store.load("j")[0]


def test_first_message_is_not_lost():
    bot.reply("f", "I want to start a bakery in Gugai")
    out = bot.reply("f", "English")
    p = store.load("f")[0]
    assert p["sector"] == "bakery" and p["area"] == "Gugai" and "own money" in text(out)


def test_custom_business_uses_the_founders_numbers():
    fid, _ = founder("pet shop")
    assert "won't guess" in text(bot.reply(fid, "is it a good idea?"))
    assert "One more number" in text(bot.reply(fid, "my price is 300"))
    bot.reply(fid, "my cost is 200")
    out = text(bot.reply(fid, "my rent is 2600"))
    assert "1 order a day to cover rent, and about 5 a day" in out     # 2600/100/26 = 1; 12600/100/26 = 4.8
    assert "above the cost" in text(bot.reply(fid, "my cost is 400"))


def test_low_volume_business_is_counted_by_the_month():
    fid, _ = founder("photography")
    out = text(bot.reply(fid, "check my idea"))
    assert "a month to cover rent" in out and " 0 " not in out


@pytest.mark.parametrize("t", ["I want to start a lottery shop", "ganja business", "sell fake brands", "லாட்டரி கடை"])
def test_illegal_business_is_refused(t):
    fid, _ = founder("tiffin")
    assert "against the law" in text(bot.reply(fid, t))


def test_small_helpers():
    assert arithmetic("40 x 60 - 900") == 1500 and arithmetic("12% of 5000") == 600 and arithmetic("9**9") is None and arithmetic("1/0") is None and arithmetic("50000") is None
    assert custom_name("I want to open a pottery studio in Gugai") == "pottery studio" and custom_name("123") is None
    assert catalog.find("two cups of tea and a message") != "tiffin"


def test_sample_stories_read_as_the_right_business():
    for l in (ROOT / "data" / "more_stories.txt").read_text(encoding="utf-8").splitlines():
        want, t = l.split("|", 1)
        assert catalog.find(t) == want, t
    for b in catalog.ALL: assert {s["outcome"] for s in store.stories(sector=b)} == {"running", "closed"}, b


def test_old_database_gets_new_stories_and_keeps_its_own():
    n = len(store.stories())
    store.add_story("I had a shop. Mine.", {"sector": {"value": "tiffin", "evidence": "x"}}, "shared", owner="me")
    with sqlite3.connect(store.db_path()) as c: c.execute("DELETE FROM stories WHERE origin='demo' AND id > 24")
    store.setup(); store.setup()
    assert len(store.stories()) == n and len(store.stories("pending")) == 1


def test_claude_answer_is_marked_and_optional(monkeypatch):
    from types import SimpleNamespace as N
    from anubhav import claude_layer
    ok = lambda stop: N(beta=N(messages=N(create=lambda **k: N(stop_reason=stop, content=[N(type="text", text="Ask two shops.")]))))
    assert claude_layer.answer("q", {}, "en") is None
    assert claude_layer.answer("q", {}, "en", ok("end_turn")) == "Ask two shops." and claude_layer.answer("q", {}, "en", ok("refusal")) is None
    fid, _ = founder("tiffin")
    monkeypatch.setenv("ANUBHAV_USE_CLAUDE", "1"); monkeypatch.setattr(claude_layer, "answer", lambda *a: "Ask two shops.")
    out = bot.reply(fid, "zxcv qwer")
    assert out[0]["text"] == "Ask two shops." and "Claude" in out[0]["why"][0]


def test_money_said_in_the_first_message_is_kept():
    bot.reply("m1", "English")
    out = text(bot.reply("m1", "i want to start a photography studio in fairlands with 2 lakh"))
    p = store.load("m1")[0]
    assert (p["sector"], p["area"], p["savings"]) == ("photography", "Fairlands", 200000) and "self-help" in out
    bot.reply("m2", "English"); bot.reply("m2", "open a gym with rent 8000")
    assert "savings" not in store.load("m2")[0]


def test_a_new_kind_of_business_named_later():
    assert catalog.find("aquarium fish shop") is None and catalog.find("fish shop") == "chicken shop" and catalog.find("catering") == "tiffin"
    fid, _ = founder("tiffin")
    out = bot.reply(fid, "what about a pottery studio")
    assert "no stories for pottery studio" in text(out) and out[-1]["chips"][0]["send"] == "change my business to pottery studio"
    assert "no stories for" not in text(bot.reply(fid, "what about my shop"))
