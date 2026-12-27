"""Does the free AI help to read stories? Rules alone against rules plus AI, on loosely worded stories.
The stories are INVENTED by the developer and few, so this shows direction, not a research result.
Run: python eval/run_ai_reader.py      (needs data/llm)
"""
import os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ["ANUBHAV_DB"] = os.path.join(tempfile.mkdtemp(), "eval.db")
from anubhav import local_ai, store
from anubhav.extract import extract
from anubhav.server import read_with_local_ai
from run_eval import FRESH, score

LOOSE = [  # written before the AI reader was first run; do not tune on these
("My sister and I put 32,000 into a small eatery at Gugai. We paid the owner 3,200 every month for the place. A plate went for 50 and making it took 31. Around 45 plates went each day. It folded within 8 months. If I did it again I would begin from my own kitchen.",
 dict(sector="tiffin", area="Gugai", capital=32000, rent_start=3200, price=50, unit_cost=31, orders_per_day=45, outcome="closed", months=8)),
("I do blouse stitching in Ammapet. The machine and table came to 22,000, all from what I had saved. People give me 170 for one, thread and lining eat up 55. Six years now and customers still come.",
 dict(sector="tailoring", area="Ammapet", capital=22000, funding="own savings", price=170, unit_cost=55, outcome="running", months=72)),
("The bank gave me 60,000 under MUDRA and I set up phone servicing at the new bus stand. The landlord takes 6,500. Each job brings 350 and parts are about 180. I handle 7 jobs a day and I'm doing fine after 3 years.",
 dict(sector="mobile repair", area="New Bus Stand", capital=60000, funding="MUDRA", rent_start=6500, price=350, unit_cost=180, orders_per_day=7, outcome="running", months=36)),
("Borrowed 25,000 from our women's self help group for idli and dosa in Shevapet. We hand over 2,800 monthly for the room. 65 people eat here daily at 40 rupees each. Two years completed and going well.",
 dict(sector="tiffin", area="Shevapet", capital=25000, funding="SHG", rent_start=2800, orders_per_day=65, price=40, outcome="running", months=24)),
("It cost me 90,000 to get the tailoring unit ready in Fairlands. The building man first asked 5,000, a year later he wanted 8,500. I could not manage and gave up the place after 14 months.",
 dict(sector="tailoring", area="Fairlands", capital=90000, rent_start=5000, rent_end=8500, reasons=["rent rise"], outcome="closed", months=14)),
("அம்மாபேட்டையில் டிபன் கடை போட்டேன். கையில் இருந்த 18,000 ரூபாயை வைத்து ஆரம்பித்தேன். இடத்துக்கு மாதம் 2,500 கொடுத்தேன். ஒரு சாப்பாடு 50 ரூபாய், எனக்கு 33 ஆகும். தினம் 40 பேர் சாப்பிட்டார்கள். 7 மாதத்தில் மூடிவிட்டேன்.",
 dict(sector="tiffin", area="Ammapet", capital=18000, rent_start=2500, price=50, unit_cost=33, orders_per_day=40, outcome="closed", months=7)),
("குகையில் தையல் வேலை செய்கிறேன். இயந்திரம் வாங்க 20,000 ஆனது. ஒரு பிளவுஸ் தைக்க 160 வாங்குகிறேன். நூல், லைனிங் 50 ஆகும். 4 வருடமாக நடக்கிறது.",
 dict(sector="tailoring", area="Gugai", capital=20000, price=160, unit_cost=50, outcome="running", months=48)),
("Suramangalam la mobile kadai. 50,000 pottu start pannen. Maasam 5,000 owner ku kuduthen. Oru naal ku 5 phone varum. 11 months la mooditten.",
 dict(sector="mobile repair", area="Suramangalam", capital=50000, rent_start=5000, orders_per_day=5, outcome="closed", months=11)),
("A cousin lent 40,000 and we served meals to hostel boys in Hasthampatti. The place was 4,500 a month. When college shut for vacation nobody turned up, so we wound up by the tenth month.",
 dict(sector="tiffin", area="Hasthampatti", capital=40000, rent_start=4500, reasons=["seasonal demand"], outcome="closed", months=10)),
("I sell meals from Swarnapuri to office staff, 38 boxes on a normal day. A box goes at 85 and I spend 52 on it. The start needed 16,000. No shop, I cook at home. It is my third year and orders are steady.",
 dict(sector="tiffin", area="Swarnapuri", orders_per_day=38, price=85, unit_cost=52, capital=16000, outcome="running")),
]

if __name__ == "__main__":
    import logging
    logging.disable(logging.INFO)
    sys.stdout.reconfigure(encoding="utf-8")
    store.setup()
    if not local_ai.start():
        sys.exit("The AI model is not installed. See README.")
    for title, data in (("Loosely worded", LOOSE), ("Fresh set", FRESH)):
        for name, read in (("rules alone", extract), ("rules + AI", lambda t: read_with_local_ai(t, extract(t)) or extract(t))):
            t0 = time.time()
            ok, wrong, missed, extra, notes = score(read, data)
            print(f"\n{title}, {len(data)} stories, {name}: {ok} right, {wrong} wrong, {missed} missed, {extra} extra | precision {ok/(ok+wrong+extra):.0%} recall {ok/(ok+wrong+missed):.0%} | {(time.time()-t0)/len(data):.0f}s each")
            for n in notes:
                print("  story %d  %s: got %s, expected %s" % n)
