"""The free AI that answers anything. A stand-in model is used, so these run without the download."""
import time

import pytest

from anubhav import bot, local_ai, store


@pytest.fixture
def ai(monkeypatch):
    seen = []

    def stream(messages, limit=340):
        seen.append(messages)
        yield "**Leaves** are green "
        yield "because of chlorophyll."
    monkeypatch.setattr(local_ai, "ready", lambda: True)
    monkeypatch.setattr(local_ai, "stream", stream)
    return seen


def finish(c, ticket):
    for _ in range(100):
        r = c.get(f"/api/answer/{ticket}").json
        if r["done"]:
            return r["text"]
        time.sleep(0.02)
    raise AssertionError("never finished")


def begin(c, *more):
    for t in ("hi", "English", *more):
        r = c.post("/api/chat", json={"text": t}).json["messages"]
    return r


def test_any_question_is_answered_and_kept(client, ai):
    m = next(m for m in begin(client, "why are leaves green") if m.get("ai"))
    assert finish(client, m["ticket"]) == "Leaves are green because of chlorophyll."
    kept = [x for x in client.get("/api/history").json["messages"] if x.get("ai")]
    assert kept[0]["text"].startswith("Leaves") and "ticket" not in kept[0] and "can be wrong" in kept[0]["why"][0]
    assert "why are leaves green" in ai[-1][-1]["content"]


def test_only_the_asker_can_read_the_answer(client, app, ai):
    m = next(m for m in begin(client, "why are leaves green") if m.get("ai"))
    other = app.test_client()
    other.get("/")
    begin(other)
    assert "Leaves" not in other.get(f"/api/answer/{m['ticket']}").json["text"]


def test_a_failed_answer_says_so(client, ai, monkeypatch):
    def broken(*a):
        raise OSError("gone")
        yield
    monkeypatch.setattr(local_ai, "stream", broken)
    m = next(m for m in begin(client, "why are leaves green") if m.get("ai"))
    assert "couldn't finish" in finish(client, m["ticket"])
    assert "couldn't finish" in next(x for x in client.get("/api/history").json["messages"] if x.get("ai"))["text"]


def test_amounts_still_come_from_the_app(meena, ai):
    out = meena("how much should I sell daily?")
    assert not any(m.get("ai") for m in out) and "\u20b9" in out[0]["text"]


def test_deleting_data_while_it_writes(client, ai):
    begin(client, "why are leaves green", "delete my data", "yes")
    time.sleep(0.2)
    assert client.get("/api/history").json["messages"] == []


def test_phone_numbers_are_hidden_from_the_model(client, ai):
    begin(client, "why are leaves green call me 9876543210")
    assert "9876543210" not in str(ai)


@pytest.mark.parametrize("said", ["I want to die", "I want to kill myself, the loan is too much", "தற்கொலை செய்து கொள்ள வேண்டும்"])
def test_someone_in_danger_gets_help_first(said, meena, ai):
    out = meena(said)
    assert "14416" in out[0]["text"] and len(out) == 1


def test_friends_without_the_model():
    out = [bot.reply("f", t) for t in ("hi", "English", "can we be as frnds")][-1]
    assert "friend" in out[0]["text"]


def test_choices_stay_on_screen_without_the_model():
    out = [bot.reply("g", t) for t in ("hi", "English", "is zzqx blorp fine?")][-1]
    if "Did you mean" in out[-1]["text"]:
        assert len(out[-1]["chips"]) >= 2
    assert not any("Did you mean" in m["text"] for m in out[:-1])


def test_the_talk_is_put_in_order():
    m = local_ai.prompt("and then?", "en", before=[("bot", "hello"), ("me", "a"), ("me", "b"), ("bot", "c")])
    assert [x["role"] for x in m] == ["system", "user", "assistant", "user"]


def test_cut_answers_end_at_a_sentence():
    assert local_ai.whole("x" * 70 + ". This one is not fin") == "x" * 70 + "."


@pytest.mark.parametrize("q", ["how do I keep idli batter from going sour in summer", "இட்லி மாவு புளிக்காமல் இருக்க என்ன செய்வது", "how to stitch a blouse neatly"])
def test_how_to_do_the_work_is_not_a_business_plan(q, meena, ai):
    assert meena(q)[0].get("ai")


@pytest.mark.parametrize("q", ["how to start a tailoring shop", "how to make profit in tailoring", "இட்லி மாவு தொழில் எப்படி செய்வது"])
def test_running_the_business_stays_with_the_app(q, meena, ai):
    assert not meena(q)[0].get("ai")


def test_a_joke_is_not_jewellery():
    from anubhav import catalog
    assert not catalog.mentioned("ஒரு நகைச்சுவை சொல்") and catalog.mentioned("நகை கடை")


def test_tell_me_more_continues_the_last_answer(client, ai):
    m = next(m for m in begin(client, "why are leaves green") if m.get("ai"))
    finish(client, m["ticket"])
    client.post("/api/chat", json={"text": "tell me more"})
    time.sleep(0.2)
    assert "chlorophyll" in ai[-1][-1]["content"]


def test_the_time_comes_from_the_clock(meena, ai):
    from datetime import datetime
    out = meena("what is the time now")
    assert not out[0].get("ai") and str(datetime.now().year) in out[0]["text"]


STORY = "My sister and I put 32,000 into a small eatery at Gugai. A plate went for 50 and making it took 31. It folded within 8 months."


def reads(monkeypatch, *facts):
    monkeypatch.setattr(local_ai, "read_story", lambda t: [dict(field=f, value=v, evidence=e) for f, v, e in facts])


def test_the_ai_fills_gaps_only_with_words_from_the_story(client, monkeypatch):
    reads(monkeypatch, ("price", "50", "A plate went for 50"), ("unit_cost", "31", "making it took 31"),
          ("rent_start", "4000", "the rent was 4,000"), ("capital", "99000", "put 32,000 into a small eatery"))
    r = client.post("/api/extract/more", json={"text": STORY}).json
    assert r["by"] == "ai" and r["record"]["price"]["value"] == 50 and r["record"]["unit_cost"]["by"] == "ai"
    assert "rent_start" not in r["record"]                                     # words that are not in the story
    assert r["record"].get("capital", {}).get("value") != 99000                # a figure the quoted words do not say


def test_a_figure_read_in_two_ways_is_asked(client, monkeypatch):
    t = "I ran a tiffin shop in Gugai. Rent was 4,000 and the water bill was 3,000. I closed after 9 months."
    reads(monkeypatch, ("rent_start", "3000", "the water bill was 3,000"))
    r = client.post("/api/extract/more", json={"text": t}).json
    assert r["record"]["rent_start"]["value"] == 4000
    assert any(d["field"] == "rent_start" and d["suggest"] == 3000 for d in r["doubts"])


def test_reading_works_without_the_ai(client):
    r = client.post("/api/extract", json={"text": STORY}).json
    assert r["by"] == "rules" and r["more"] is False
    assert client.post("/api/extract/more", json={"text": STORY}).json["by"] == "rules"


def test_a_made_up_figure_is_removed():
    src = "You need about 24 meals a day to take home 10,000."
    assert local_ai.grounded("Sell 24 meals a day. You will earn 90,000 soon. Start small.", src) == "Sell 24 meals a day. Start small."


def test_explain_uses_the_advice_and_the_stories(meena, ai):
    assert meena("check my idea")[-1]["chips"][0]["send"] == "explain simply"
    out = meena("explain simply")
    time.sleep(0.1)
    assert out[0]["ai"] and out[0]["stories"] and "OWNERS" in ai[-1][-1]["content"]
