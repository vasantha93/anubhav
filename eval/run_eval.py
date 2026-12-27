"""How well does extraction do on stories worded differently from the demo set?
The stories are INVENTED by the developer, so treat this as a regression check, not a research result.
Run: python eval/run_eval.py            (offline rules)
     ANUBHAV_USE_CLAUDE=1 python eval/run_eval.py   (Claude; costs money)
"""
import os, re, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ["ANUBHAV_DB"] = os.path.join(tempfile.mkdtemp(), "eval.db")
from anubhav import advice, store
from anubhav.extract import check, extract
from anubhav.claude_layer import enabled, extract_with_claude

G = [
("My mess was in Gugai. I put in forty five thousand rupees. The rent was 4,500 a month. Students stopped coming in the holidays. After 9 months I shut down.",
 dict(sector="tiffin", area="Gugai", capital=45000, rent_start=4500, reasons=["seasonal demand"], outcome="closed", months=9)),
("Two years back I began selling idli in Ammapet. My savings of 12,000 went into it. No rent, it is my house. Now I sell 80 plates every day at 30 rupees. Business continues well.",
 dict(sector="tiffin", area="Ammapet", capital=12000, funding="own savings", orders_per_day=80, price=30, outcome="running")),
("We nearly closed in the first year, but my tailoring shop in Shevapet is still open. Started with a loan of 40,000. Rent 3,500. I charge 220 for a blouse.",
 dict(sector="tailoring", area="Shevapet", capital=40000, rent_start=3500, price=220, outcome="running")),
("I took 1 lakh from a moneylender for a food stall near the new bus stand. Interest ate everything. I gave up after 5 months.",
 dict(sector="tiffin", area="New Bus Stand", capital=100000, funding="moneylender", reasons=["costly borrowing"], outcome="closed", months=5)),
("The shop next door closed but mine did not. I stitch 10 blouses a day in Hasthampatti. The owner raised the rent from 4,000 to 6,000. Still running after 7 years.",
 dict(sector="tailoring", area="Hasthampatti", orders_per_day=10, rent_start=4000, rent_end=6000, reasons=["rent rise"], outcome="running", months=84)),
("I spent 75,000 on a mobile shop in Suramangalam. Rent was 7,000. Three other shops opened and we had competition. Closed in 10 months.",
 dict(sector="mobile repair", area="Suramangalam", capital=75000, rent_start=7000, reasons=["competition"], outcome="closed", months=10)),
("குகை பகுதியில் தையல் கடை. மகளிர் குழுவில் 20,000 ரூபாய் கடன் வாங்கி ஆரம்பித்தேன். வாடகை 2,000 ரூபாய். ஒரு நாளைக்கு 4 பிளவுஸ் தைக்கிறேன். 3 வருடமாக நடத்தி வருகிறேன்.",
 dict(sector="tailoring", area="Gugai", capital=20000, funding="SHG", rent_start=2000, orders_per_day=4, outcome="running", months=36)),
("செவ்வாய்ப்பேட்டையில் உணவு கடை. ஐம்பது ஆயிரம் முதலீடு செய்தேன். கடன் சொல்லி சாப்பிட்டவர்கள் பணம் தரவில்லை. ஒரு வருடத்தில் மூடிவிட்டேன்.",
 dict(sector="tiffin", area="Shevapet", capital=50000, reasons=["credit given"], outcome="closed", months=12)),
("அழகாபுரத்தில் டிபன் கடை வைத்தேன். வாடகை 3,000 ரூபாயில் இருந்து 5,000 ரூபாய் ஆனது. காய்கறி விலை உயர்ந்தது. 11 மாதத்தில் நிறுத்திவிட்டேன்.",
 dict(sector="tiffin", area="Alagapuram", rent_start=3000, rent_end=5000, reasons=["rent rise", "input prices"], outcome="closed", months=11)),
("Naan Fairlands la tiffin kadai vechen. 30,000 loan vaangi start panninen. Rent 4,000. Food waste aachu. 6 months la close pannitten.",
 dict(sector="tiffin", area="Fairlands", capital=30000, rent_start=4000, reasons=["wastage"], outcome="closed", months=6)),
("I do catering from Swarnapuri. Each meal costs me 48 and I sell it at 80. About 25 meals per day. My mother was ill so I had to stop after 15 months.",
 dict(sector="tiffin", area="Swarnapuri", unit_cost=48, price=80, orders_per_day=25, reasons=["health or family"], outcome="closed", months=15)),
("I have been stitching uniforms in Kondalampatti for 2 years. Invested 35,000, rent 1,800. The shop is still running but school money comes late.",
 dict(sector="tailoring", area="Kondalampatti", capital=35000, rent_start=1800, outcome="running", months=24)),
]


# Written after the rules were tuned on G. Do not tune on these.
FRESH = [
("Started a dosa cart in Hasthampatti with 28,000 rupees from my husband. Around 90 plates get sold daily. The rent is only 1,500. Oil price has doubled. It has been 20 months and we are still running.",
 dict(sector="tiffin", area="Hasthampatti", capital=28000, orders_per_day=90, rent_start=1500, reasons=["input prices"], outcome="running", months=20)),
("I had a ladies tailor shop in Fairlands for three years. My landlord increased the rent from 6,000 to 11,000 and I had to stop. I had invested 65,000.",
 dict(sector="tailoring", area="Fairlands", capital=65000, rent_start=6000, rent_end=11000, reasons=["rent rise"], outcome="closed", months=36)),
("In Alagapuram I ran a meals shop. Two regular offices never paid me, about 18,000 is still pending. Rent 3,800. We shut the shop in 7 months.",
 dict(sector="tiffin", area="Alagapuram", rent_start=3800, reasons=["credit given"], outcome="closed", months=7)),
("கொண்டலாம்பட்டியில் வீட்டிலேயே தையல் செய்கிறேன். என் சேமிப்பு 15,000 ரூபாயில் இயந்திரம் வாங்கினேன். ஒரு பிளவுஸ் 150 ரூபாய்க்கு விற்கிறேன். 2 வருடமாக நடத்துகிறேன்.",
 dict(sector="tailoring", area="Kondalampatti", capital=15000, funding="own savings", price=150, outcome="running", months=24)),
("சூரமங்கலத்தில் மொபைல் கடை. 60,000 ரூபாய் கடன். வாடகை 5,500 ரூபாய். பக்கத்தில் மூன்று கடைகள் திறந்தார்கள். 9 மாதத்தில் மூடிவிட்டேன்.",
 dict(sector="mobile repair", area="Suramangalam", capital=60000, rent_start=5500, reasons=["competition"], outcome="closed", months=9)),
("Our catering unit in Gugai took a MUDRA loan of 2 lakh. We charge 120 a plate and spend 85 on it. We do 60 plates a day. It is still running after 5 years.",
 dict(sector="tiffin", area="Gugai", capital=200000, funding="MUDRA", price=120, unit_cost=85, orders_per_day=60, outcome="running", months=60)),
("I opened a boutique in Swarnapuri and spent 1.2 lakh. Dresses were delivered late in the festival season and people went elsewhere. I wound up after 16 months.",
 dict(sector="tailoring", area="Swarnapuri", capital=120000, reasons=["late delivery"], outcome="closed", months=16)),
("Shevapet la mess nadathinen. Rent 4,200. Daily 40 meals. Leftover romba jaasthi. 10 months la close pannitten.",
 dict(sector="tiffin", area="Shevapet", rent_start=4200, orders_per_day=40, reasons=["wastage"], outcome="closed", months=10)),
]


def score(read, G):
    ok = wrong = missed = extra = 0
    notes = []
    for i, (t, g) in enumerate(G, 1):
        r = {k: v["value"] for k, v in read(t).items() if k != "lesson"}
        for k, v in g.items():
            got = r.get(k)
            if (sorted(got) == sorted(v)) if isinstance(v, list) and got else got == v: ok += 1
            elif got is None: missed += 1; notes.append((i, k, "missed", v))
            else: wrong += 1; notes.append((i, k, got, v))
        for k in r.keys() - g.keys(): extra += 1; notes.append((i, k, r[k], "not in gold"))
    return ok, wrong, missed, extra, notes


def slips():
    """Multiply one rent or price by ten, as speech recognition can. How many are questioned?"""
    seen = caught = 0
    ask = lambda r: any(d["value"] is not None for d in check(r, advice.usual(r.get("sector", {}).get("value"))))
    false = sum(ask(extract(t)) for t, g in G + FRESH)
    for t, g in G + FRESH:
        for f in ("rent_start", "rent_end", "price", "capital"):
            if f in g:
                bad = re.sub(rf"(?<![\d,]){g[f]:,}(?![\d,])", f"{g[f]*10:,}", t, count=1)
                r = extract(bad)
                if bad != t and r.get(f, {}).get("value") == g[f] * 10:
                    seen += 1
                    caught += ask(r)
    return seen, caught, false, len(G + FRESH)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    store.setup()
    read = (lambda t: extract_with_claude(t) or extract(t)) if enabled() else extract
    for title, data in (("Tuned-on set", G), ("Fresh set", FRESH)):
        ok, wrong, missed, extra, notes = score(read, data)
        print(f"\n{title}, {len(data)} stories: {ok} right, {wrong} wrong, {missed} missed, {extra} extra")
        print(f"precision {ok/(ok+wrong+extra):.0%}  recall {ok/(ok+wrong+missed):.0%}")
        for n in notes: print("  story %d  %s: got %s, expected %s" % n)
    print("\nTen-times slips: %d made, %d questioned. Correct stories questioned by mistake: %d of %d" % slips())
