"""The conversation. One function, reply(founder, text) -> list of messages.

A message is {"text", "chips":[{"label","send"}], "stories":[ids], "why":[lines], "links":[{"label","url"}], "bars":[…]}.
When the free AI is still writing, the message also has a "ticket"; the page asks /api/answer/<ticket> until it is done.
"""
import re
import secrets
import threading
from datetime import date, datetime, timedelta

from . import advice, catalog, ledger, local_ai, store, understand
from .answers import BANNED, FOLLOW, TERMS, UNSURE, Answers, arithmetic, custom_name, is_question
from .claude_layer import extract_with_claude
from .extract import AREAS, REASONS, check, extract, has, numbers, scrub

FEE = 100
SORRY = ("I couldn't finish that answer. Please ask it again.", "அந்தப் பதிலை முடிக்க முடியவில்லை. மீண்டும் கேளுங்கள்.")
REASON_TA = {"wastage": "உணவு வீணானது", "rent rise": "வாடகை உயர்வு", "competition": "அதிக போட்டி", "credit given": "கடன் கொடுத்து பணம் வராதது",
             "costly borrowing": "அதிக வட்டிக் கடன்", "late delivery": "தாமதமான டெலிவரி", "input prices": "பொருட்களின் விலை உயர்வு",
             "health or family": "உடல்நலம் அல்லது குடும்பம்", "seasonal demand": "விடுமுறை கால விற்பனை குறைவு"}
AREA_TA = {"Salem": "சேலம்", "New Bus Stand": "புதிய பேருந்து நிலையம்", "Fairlands": "ஃபேர்லேண்ட்ஸ்", "Hasthampatti": "அஸ்தம்பட்டி", "Ammapet": "அம்மாபேட்டை",
           "Suramangalam": "சூரமங்கலம்", "Gugai": "குகை", "Shevapet": "செவ்வாய்ப்பேட்டை", "Alagapuram": "அழகாபுரம்", "Kondalampatti": "கொண்டலாம்பட்டி", "Swarnapuri": "ஸ்வர்ணபுரி"}
YES = ["yes", "yeah", "ok", "sure", "agree", "ஆம்", "ஆமாம்", "சரி"]
NO = ["no", "not", "don't", "skip", "இல்லை", "வேண்டாம்"]
FORGET = ["delete my data", "erase my data", "delete my account data", "என் தகவலை அழி"]
CLOSING = re.compile(r"(?<![a-z])(closed my|closing my|shut my|i closed|i have closed|i want to close my|i am shutting down|exit interview)|கடையை மூடி|கடையை மூடப்", re.I)
HOWTO = re.compile(r"\bhow (?:do|can|to|should|did|does)\b.*\b(keep|make|cook|store|clean|fix|repair|prevent|avoid|stop|wash|sew|stitch|cut|bake|mix|remove|preserve|soften|grow|feed|prepare|use|sharpen|iron|dry)\b|\b(recipe|ingredients)\b|(செய்வது|செய்ய வேண்டும்|வைப்பது|எப்படி).*(புளி|கெட|சுத்த|சமை|தைப்ப|துவை|உலர்)|(புளி|கெட|சுத்த|சமை|தைப்ப|துவை|உலர்).*(செய்வது|செய்ய வேண்டும்|வைப்பது|எப்படி)", re.I)
CLOCK = re.compile(r"^\s*(what(?:'?s| is)? (?:the )?(?:time|date|day)(?: is it)?(?: now| today)?|what (?:time|day|date) is (?:it|today)(?: now| today)?|(?:today'?s?|current) (?:date|time|day)|(?:இப்போது |இப்ப )?(?:மணி என்ன|நேரம் என்ன)|இன்று என்ன (?:தேதி|கிழமை|நாள்))\s*\??\s*$", re.I)
MONEYWISE = re.compile(r"\b(profit|money|sell|sales|business|shop|loan|rent|customers?|start|open|earn|price|cost)\b|தொழில்|கடை|லாப|பண|விற்|வாடகை|கடன்|விலை|தொடங்", re.I)
DESPAIR = re.compile(r"\b(suicid\w*|kill myself|end my life|want to die|don'?t want to live|no reason to live|harm myself|hurt myself|better off dead|saganum|saaganum|sethudalam)\b|தற்கொலை|சாக(?:லாம்|ணும்|வேண்டும்| வேண்டும்)|செத்து(?:விட|ட)|வாழ (?:விரும்பவில்லை|பிடிக்கவில்லை)|உயிரை (?:விட|மாய்)", re.I)
DONE, APPLIED = ["done", "received", "got", "finished", "கிடைத்த", "முடிந்த"], ["applied", "submitted", "விண்ணப்பித்த"]
COMMANDS = {"check my idea": "idea", "where should i start": "place", "money": "money", "register": "register", "talk to a mentor": "mentor", "daily accounts": "daily", "loan file": "loanfile",
            "this week": "week", "bank interview": "interview", "customer message": "message", "my menu link": "menu", "steps": "steps", "help": "steps", "undo": "undo", "project report": "report",
            "help me choose": "which", "explain simply": "explain", "all businesses": "list_all"}  # what the buttons send
INTENTS = [  # single words; anything longer goes to the language model in understand.py. First match wins.
    ("undo", ["undo", "திரும்ப எடு"]),
    ("interview", ["interview", "bank question", "நேர்காணல்"]),
    ("loanfile", ["loan file", "bigger loan", "கடன் கோப்பு"]),
    ("message", ["message", "promot"]),
    ("menu", ["menu", "price list", "மெனு"]),
    ("week", ["week", "profit", "summary", "account", "வார", "லாப", "கணக்கு"]),
    ("daily", ["daily", "தினசரி"]),
    ("mentor", ["mentor", "பேச வேண்டும்", "வழிகாட்டி"]),
    ("register", ["register", "registration", "udyam", "fssai", "gst", "licen", "பதிவு", "உரிமம்"]),
    ("money", ["money", "loan", "scheme", "subsidy", "fund", "பணம்", "கடன்", "மானியம்", "திட்ட"]),
    ("place", ["where", "place", "area", "location", "எங்கே", "இடம்"]),
    ("idea", ["idea", "யோசனை", "சரியாக வருமா"]),
    ("steps", ["help", "steps", "start", "hi", "hello", "உதவி", "வணக்கம்"]),
]
QUESTIONS = [  # patterns clear enough not to need the model
    ("money", r"how much.*(invest|to start|capital)|முதலீடு எவ்வளவு|எவ்வளவு முதலீடு"),
    ("idea", r"profitable|worth it|how (much|many).*(must|should|need to|do i) sell|லாபகரமா|லாபம் வருமா|எவ்வளவு விற்க"),
]


def rs(n):
    """Indian digit grouping: 125000 -> ₹1,25,000"""
    n = round(n)
    s, sign = str(abs(n)), "-" if n < 0 else ""
    if len(s) > 3:
        s = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", s[:-3]) + "," + s[-3:]
    return f"{sign}₹{s}"


class Talk(Answers):
    def __init__(self, fid):
        self.fid = fid
        p, s = store.load(fid)
        self.new = p is None
        self.p, self.s = p or {}, s or {}
        self.out, self.offered = [], False

    def L(self, en, ta):
        return ta if self.p.get("lang") == "ta" else en

    def say(self, en, ta, chips=(), **kw):
        self.out.append({"text": self.L(en, ta), "chips": [{"label": self.L(a, b), "send": c} for a, b, c in chips], **kw})

    @property
    def biz(self):
        return self.L(*catalog.name(self.p.get("sector")))

    @property
    def one(self):
        return self.L(*catalog.one(self.p.get("sector")))

    def at(self, a):
        return self.L(a, AREA_TA.get(a, a))

    def reason(self, r):
        return self.L(r, REASON_TA.get(r, r))

    # ---------- joining
    ASK = ["sector", "area", "savings", "shg", "woman", "scst"]

    def ask(self):
        nxt = next((f for f in self.ASK if f not in self.p), None)
        self.s["ask"] = nxt
        yn = [("Yes", "ஆம்", "yes"), ("No", "இல்லை", "no")]
        if not self.s.get("met"):
            self.s["met"] = True
            self.out.insert(0, {"chips": [], "text": self.L("I'm Anubhav. My advice comes from people who ran the same business near you, including those who had to close.\n\nYour answers and accounts stay private. I never share them unless you ask me to.",
                         "நான் அனுபவ். உங்கள் ஊரில் இதே தொழில் செய்தவர்களின் அனுபவத்திலிருந்து சொல்கிறேன். கடையை மூடியவர்களின் அனுபவமும் இதில் உண்டு.\n\nஉங்கள் பதில்களும் கணக்கும் ரகசியம். நீங்கள் சொல்லாமல் யாரிடமும் பகிர மாட்டேன்.")})
        if nxt == "sector":
            self.say("What business do you want to start, or already run? You can type any business.", "என்ன தொழில் தொடங்க விரும்புகிறீர்கள், அல்லது நடத்துகிறீர்கள்? எந்தத் தொழிலையும் சொல்லலாம்.",
                     [("Help me choose", "தேர்வு செய்ய உதவுங்கள்", "help me choose"), ("Tiffin", "டிபன்", "tiffin"), ("Tailoring", "தையல்", "tailoring"), ("Bakery", "பேக்கரி", "bakery"), ("Tea stall", "டீ கடை", "tea stall"), ("Beauty parlour", "அழகு நிலையம்", "beauty parlour"), ("Grocery", "மளிகை", "grocery")])
        elif nxt == "area":
            self.say("This pilot covers Salem. Which area are you thinking of?", "இந்த முன்னோட்டம் சேலத்துக்கு மட்டும். எந்தப் பகுதியை நினைக்கிறீர்கள்?",
                     [("Not decided", "முடிவு செய்யவில்லை", "not decided"), ("From home", "வீட்டிலிருந்து", "from home")] + [(a, AREA_TA[a], a) for a in ("Fairlands", "Hasthampatti", "Ammapet", "New Bus Stand")])
        elif nxt == "savings":
            self.say("How much of your own money can you put in?", "உங்கள் சொந்தப் பணம் எவ்வளவு போட முடியும்?", [(f"₹{n:,}", f"₹{n:,}", str(n)) for n in (5000, 10000, 20000, 50000)])
        elif nxt == "shg":
            self.say("Are you in a self-help group?", "நீங்கள் மகளிர் சுய உதவிக் குழுவில் இருக்கிறீர்களா?", yn)
        elif nxt == "woman":
            self.say("Some schemes give women more support. Is the owner a woman?", "சில திட்டங்களில் பெண்களுக்குக் கூடுதல் உதவி உண்டு. உரிமையாளர் பெண்ணா?", yn + [("Skip", "தவிர்", "skip")])
        elif nxt == "scst":
            self.say("Some schemes give SC/ST founders more support. Does this apply to you? You can skip this.", "சில திட்டங்களில் SC/ST பிரிவினருக்குக் கூடுதல் உதவி உண்டு. இது உங்களுக்குப் பொருந்துமா? தவிர்க்கலாம்.", yn + [("Skip", "தவிர்", "skip")])
        else:
            self.steps(first=True)

    def answer(self, field, t):
        low = t.lower().strip()
        words = set(re.findall(r"[a-z']+|[\u0B80-\u0BFF]+", low))
        yes, no = bool(words & set(YES)), bool(words & set(NO))
        if field in ("shg", "woman", "scst"):
            if field in ("woman", "scst") and words & {"skip", "தவிர்"}:
                self.p[field] = None
            elif yes != no:
                self.p[field] = yes
            else:
                return False
        elif field == "area":
            area = next((a for a, w in AREAS.items() if has(t, w)), None)
            if not area and not (no or "home" in words or "வீட்டிலிருந்து" in words or "decided" in words or "செய்யவில்லை" in words):
                return False
            self.p.update(area=area, home="home" in words or "வீட்டிலிருந்து" in words)
        elif field == "savings":
            ns = numbers(t)
            if not ns and not no:
                return False
            v = ns[0][0] if ns else 0
            if v > 5000000:
                self.say(f"I heard {rs(v)}. That is very high. Please say the amount again.", f"{rs(v)} என்று கேட்டது. இது மிக அதிகம். தொகையை மீண்டும் சொல்லுங்கள்.")
                return True
            self.p["savings"] = v
        return True

    # ---------- the steps
    def steps(self, first=False):
        self.s["ask"] = None
        chips = [("1. Check my idea", "1. யோசனை சரியா?", "check my idea"), ("2. Find a place", "2. எங்கே தொடங்க?", "where should I start"),
                 ("3. Arrange money", "3. பணம்", "money"), ("4. Register", "4. பதிவு", "register"), ("5. Talk to someone", "5. அனுபவசாலியுடன் பேச", "talk to a mentor"),
                 ("6. Daily accounts", "6. தினசரி கணக்கு", "daily accounts"), ("7. Loan file", "7. கடன் கோப்பு", "loan file")]
        self.say(("Thank you, I have what I need. " if first else "") + "What shall we do next? Tap one, or just speak.",
                 ("நன்றி. " if first else "") + "அடுத்து என்ன செய்யலாம்? ஒன்றைத் தொடுங்கள், அல்லது பேசுங்கள்.", chips)

    def caveat(self, ev):
        lines = [self.L("These are stories people chose to share, not a survey. Use them as warnings, not as odds.",
                        "இவை மக்கள் விரும்பிப் பகிர்ந்த அனுபவங்கள், கணக்கெடுப்பு அல்ல. எச்சரிக்கையாக எடுத்துக்கொள்ளுங்கள்.")]
        if ev["few"]:
            lines.append(self.L(f"Only {ev['n']} stories, so this is weak evidence.", f"{ev['n']} அனுபவங்கள் மட்டுமே உள்ளன, எனவே இது உறுதியான சான்று அல்ல."))
        if ev["demo"]:
            lines.append(self.L("Demo data: these stories are invented for testing.", "சோதனைத் தரவு: இந்த அனுபவங்கள் சோதனைக்காக உருவாக்கப்பட்டவை."))
        return lines

    def idea(self):
        ev = advice.evidence(self.p["sector"], self.p.get("area"))
        where_en = self.p["area"] if ev["ring"] == "area" else "Salem"
        plan = advice.unit_plan(self.p)
        if not ev["n"] and not plan:
            return self.ask_numbers()
        top = ev["reasons"][:3]
        en = f"I found {ev['n']} {self.biz} stories in {where_en}: {ev['running']} still running, {ev['closed']} closed."
        ta = f"{self.at(where_en)} பகுதியில் {ev['n']} {self.biz} அனுபவங்கள் உள்ளன: {ev['running']} இன்னும் நடக்கின்றன, {ev['closed']} மூடப்பட்டன."
        if not ev["n"]:
            en = f"I have no {self.biz} stories yet, so I won't guess how others did. Here is what your own numbers say."
            ta = f"{self.biz} அனுபவங்கள் இன்னும் இல்லை. ஊகிக்க மாட்டேன். உங்கள் எண்கள் சொல்வது இது."
        elif self.p.get("area") and ev["ring"] == "town":
            en = f"Too few stories in {self.p['area']} alone, so I looked across Salem. " + en
            ta = f"{self.at(self.p['area'])} பகுதியில் மட்டும் அனுபவங்கள் குறைவு, அதனால் சேலம் முழுவதும் பார்த்தேன். " + ta
        if top:
            en += "\n\nWhy they closed: " + ", ".join(f"{r} ({n})" for r, n in top) + "."
            ta += "\n\nமூடிய காரணங்கள்: " + ", ".join(f"{self.reason(r)} ({n})" for r, n in top) + "."
        why = self.caveat(ev) if ev["n"] else []
        if plan:
            if not plan["rent"]:
                en += "\n\nYou pay no rent, so you need " + self.target(plan, "en") + "."
                ta += "\n\nவாடகை இல்லை. " + self.target(plan, "ta") + " தேவை."
            elif plan["earn_month"] < advice.DAYS:  # few, large sales: count by the month
                en += f"\n\nYou need about {self.each(plan['cover_month'])} a month to cover rent, and about {plan['earn_month']} a month to take home {rs(advice.TAKE_HOME)}."
                ta += f"\n\nவாடகைக்கு மட்டும் மாதம் சுமார் {plan['cover_month']} {self.one} தேவை. மாதம் {rs(advice.TAKE_HOME)} கையில் வர சுமார் {plan['earn_month']} தேவை."
            else:
                en += f"\n\nYou need about {self.each(plan['cover'])} a day to cover rent, and about {plan['earn']} a day to take home {rs(advice.TAKE_HOME)} a month."
                ta += f"\n\nவாடகைக்கு மட்டும் ஒரு நாளைக்கு சுமார் {plan['cover']} {self.one} தேவை. மாதம் {rs(advice.TAKE_HOME)} கையில் வர சுமார் {plan['earn']} தேவை."
            if plan["typical"] and plan["earn_month"] > plan["typical"] * advice.DAYS * 1.1:
                usual = plan["typical"] if plan["typical"] >= 1 else plan["typical"] * advice.DAYS
                per = ("a day", "ஒரு நாளைக்கு") if plan["typical"] >= 1 else ("a month", "மாதம்")
                en += f" A usual shop sells about {usual:.0f} {per[0]}, so this is a warning sign."
                ta += f" வழக்கமாக ஒரு கடை {per[1]} சுமார் {usual:.0f} தான் விற்கிறது. இது எச்சரிக்கை."
            why.insert(0, self.L(f"Math: price {rs(plan['price'])} − cost {rs(plan['cost'])} = {rs(plan['margin'])} each. Rent {rs(plan['rent'])}. {advice.DAYS} working days.",
                                 f"கணக்கு: விலை {rs(plan['price'])} − செலவு {rs(plan['cost'])} = ஒன்றுக்கு {rs(plan['margin'])}. வாடகை {rs(plan['rent'])}. {advice.DAYS} வேலை நாட்கள்."))
            own = self.p.get("price") and self.p.get("unit_cost")
            why.insert(1, self.L("Price and cost are your own figures.", "விலையும் செலவும் நீங்கள் சொன்னவை.") if own else self.rough_note() if plan["rough"] else self.L("Price and cost are middle values from the stories. Say \"my price is 70\" or \"my cost is 45\" to use yours.",
                                 "விலையும் செலவும் அனுபவங்களின் நடு மதிப்பு. உங்களுடையதைப் பயன்படுத்த \"என் விலை 70\" அல்லது \"என் செலவு 45\" என்று சொல்லுங்கள்."))
        test = catalog.test(self.p["sector"])
        en += "\n\nDo this first: " + test[0]
        ta += "\n\nமுதலில் இதைச் செய்யுங்கள்: " + test[1]
        self.say(en, ta, [("Where should I start?", "எங்கே தொடங்க?", "where should I start"), ("How do I start?", "எப்படித் தொடங்க?", "how to start"), ("Talk to one of them", "அவர்களில் ஒருவருடன் பேச", "talk to a mentor")],
                 stories=[s["id"] for s in ev["items"]], why=why)

    def place(self):
        r = advice.places(self.p["sector"])
        if not r["rows"]:
            return self.say("I don't have map data yet, so I can't compare areas.", "வரைபடத் தரவு இன்னும் இல்லை. பகுதிகளை ஒப்பிட முடியாது.")
        best, worst = r["rows"][:3], max(r["rows"], key=lambda a: a["closed"] - a["running"])
        def line(a):
            rent = self.L(f"rent about {rs(a['rent'])}", f"வாடகை சுமார் {rs(a['rent'])}") if a["rent"] else self.L("rent not known", "வாடகை தெரியவில்லை")
            past = self.L(f"{a['running']} running, {a['closed']} closed", f"{a['running']} நடக்கிறது, {a['closed']} மூடியது")
            return f"• {self.at(a['name'])}: {rent}, {past}"
        en = "Best areas to look at first:\n" + "\n".join(map(line, best))
        ta = "முதலில் பார்க்க வேண்டிய பகுதிகள்:\n" + "\n".join(map(line, best))
        if worst["closed"] > worst["running"]:
            en += f"\n\nBe careful with {worst['name']}: {worst['closed']} closed there in my stories."
            ta += f"\n\n{self.at(worst['name'])} பகுதியில் கவனம்: என் அனுபவங்களில் {worst['closed']} கடைகள் மூடப்பட்டன."
        en += "\n\nGo and stand there at your busiest hour for one day before you pay any advance."
        ta += "\n\nமுன்பணம் கொடுக்கும் முன் ஒரு நாள் அங்கே சென்று கூட்டம் வரும் நேரத்தில் பாருங்கள்."
        self.say(en, ta, [(f"Choose {a['name']}", f"{self.at(a['name'])} தேர்வு", f"my area is {a['name']}") for a in best], stories=[i for a in best for i in a["ids"]],
                 bars=[{"name": self.at(a["name"]), "score": a["score"], "parts": {k: round(v, 2) for k, v in a["parts"].items()}} for a in r["rows"]],
                 why=[self.L("Score: customers nearby 35%, past stories 25%, few rivals 20%, low rent 20%.", "மதிப்பெண்: அருகில் வாடிக்கையாளர் 35%, முந்தைய அனுபவம் 25%, குறைந்த போட்டி 20%, குறைந்த வாடகை 20%."),
                      self.L(f"Places within {r['radius']} m come from {r['source']}, {r['fetched']}. Many small shops are missing from the map, so check rivals yourself.",
                             f"{r['radius']} மீட்டருக்குள் உள்ள இடங்கள்: {r['source']}, {r['fetched']}. பல சிறு கடைகள் வரைபடத்தில் இல்லை. போட்டியை நேரில் பாருங்கள்."),
                      self.L("Rent and past results come from the stories, which are invented demo data for now.", "வாடகையும் முந்தைய நிலையும் அனுபவங்களிலிருந்து வருகின்றன. இப்போது இவை சோதனைத் தரவு.")])

    def money(self):
        m = advice.money(self.p)
        if not m:
            return self.say("How much do you think you need to start? Say \"I need 60000\".", "தொடங்க எவ்வளவு தேவை என்று நினைக்கிறீர்கள்? \"எனக்கு 60000 தேவை\" என்று சொல்லுங்கள்.")
        src = self.L("middle value from people still running", "இன்னும் நடத்துபவர்களின் நடு மதிப்பு") if m["ids"] else self.L("a rough estimate, not survey data", "தோராயமான மதிப்பு, கணக்கெடுப்பு அல்ல") if m["rough"] else self.L("your figure", "நீங்கள் சொன்னது")
        en = f"To start you need about {rs(m['need'])} ({src})." + (f" You have {rs(m['own'])}." if "savings" in self.p else "")
        ta = f"தொடங்க சுமார் {rs(m['need'])} தேவை ({src})." + (f" உங்களிடம் {rs(m['own'])} உள்ளது." if "savings" in self.p else "")
        if not m["gap"]:
            return self.say(en + "\n\nYou may not need a loan. Start small and keep some money aside.", ta + "\n\nகடன் தேவைப்படாமல் இருக்கலாம். சிறிதாகத் தொடங்கி, கொஞ்சம் பணத்தைச் சேமித்து வையுங்கள்.",
                            [("Register", "பதிவு", "register")], stories=m["ids"])
        en += f" The gap is {rs(m['gap'])}.\n\n" + "\n".join(f"• {s['name']}: {s['why']['en']}" for s in m["schemes"])
        ta += f" பற்றாக்குறை {rs(m['gap'])}.\n\n" + "\n".join(f"• {s['name']}: {s['why']['ta']}" for s in m["schemes"])
        en += "\n\nPlease don't borrow from a moneylender while these are open to you. The bank decides, so nothing here is guaranteed."
        ta += "\n\nஇந்த வழிகள் இருக்கும்போது வட்டிக்காரரிடம் கடன் வாங்காதீர்கள். முடிவு வங்கியுடையது, எனவே எதுவும் உறுதி அல்ல."
        why = [self.L(f"Repaying {rs(m['gap'])} over {advice.LOAN_MONTHS} months at an assumed {advice.LOAN_RATE:.0%} interest is about {rs(m['emi'])} a month.",
                      f"{rs(m['gap'])} கடனை {advice.LOAN_MONTHS} மாதத்தில், {advice.LOAN_RATE:.0%} வட்டி என்று கொண்டால், மாதம் சுமார் {rs(m['emi'])} கட்ட வேண்டும்."),
               self.L(f"Scheme rules checked on {advice.SCHEMES['checked']}. Confirm them before you apply.", f"திட்ட விதிகள் {advice.SCHEMES['checked']} அன்று பார்க்கப்பட்டன. விண்ணப்பிக்கும் முன் உறுதி செய்யுங்கள்.")]
        if m["funded"]:
            why.append(self.L("In the stories, " + ", ".join(f"{n} used {k}" for k, n in m["funded"].items()) + ".", "அனுபவங்களில்: " + ", ".join(f"{k} மூலம் {n} பேர்" for k, n in m["funded"].items()) + "."))
        self.say(en, ta, [("Practise the bank interview", "வங்கி நேர்காணல் பயிற்சி", "bank interview"), ("Register first", "முதலில் பதிவு", "register")],
                 stories=m["funded_ids"], why=why, links=[{"label": s["name"], "url": s["url"]} for s in m["schemes"]] +
                 ([{"label": self.L("Open my project report", "என் திட்ட அறிக்கை"), "url": "/report"}] if self.joined else []))

    def register(self, t=""):
        low, done = t.lower(), self.p.setdefault("reg", {})
        for k in ("udyam", "fssai", "gst", "trade", "permit"):
            if k in low and has(low, DONE):
                done[k] = "done"
            elif k in low and has(low, APPLIED):
                done[k] = "applied"
        items = advice.registrations(self.p, ledger.yearly_sales(self.fid))
        def line(r, l):
            mark = {"done": self.L("DONE", "முடிந்தது"), "applied": self.L("APPLIED", "விண்ணப்பித்தாயிற்று")}.get(done.get(r["id"])) or (
                self.L("NOW", "இப்போது") if r["now"] else self.L("SOON", "விரைவில்") if r.get("soon") else self.L("LATER", "பிறகு"))
            return f"• {r['name']} [{mark}]: {r['why'][l]}\n   {self.L('Keep ready', 'தயாராக வையுங்கள்')}: {r['docs'][l]}"
        chips = [(f"{r['name']} applied", f"{r['name']} விண்ணப்பித்தேன்", f"{r['id']} applied") if r["id"] not in done else (f"{r['name']} received", f"{r['name']} கிடைத்தது", f"{r['id']} received")
                 for r in items if r["now"] and done.get(r["id"]) != "done"]
        self.say("Your registration list:\n" + "\n".join(line(r, "en") for r in items) + "\n\nTake the filled sheet to a Common Service Centre. Never send your Aadhaar number in this chat.",
                 "உங்கள் பதிவுப் பட்டியல்:\n" + "\n".join(line(r, "ta") for r in items) + "\n\nநிரப்பிய தாளை பொது சேவை மையத்துக்குக் கொண்டு செல்லுங்கள். ஆதார் எண்ணை இந்த உரையாடலில் அனுப்ப வேண்டாம்.",
                 chips, links=[{"label": self.L("Open my filled sheet for the centre", "சேவை மையத்துக்கான தாள்"), "url": "/csc"}] * self.joined + [{"label": r["name"], "url": r["url"]} for r in items if r["url"]])

    # ---------- mentor
    def mentor(self):
        ms = [s for s in store.stories(sector=self.p["sector"]) if s["mentor"]]
        mine = store.calls(self.fid)
        done = next((c for c in mine if c["status"] == "done" and not c["rating"]), None)
        if done:
            self.s["ask"], self.s["call"] = "rating", done["id"]
            return self.say("How useful was your call, from 1 to 5?", "அழைப்பு எவ்வளவு பயனுள்ளதாக இருந்தது? 1 முதல் 5 வரை.", [(str(i), str(i), str(i)) for i in range(1, 6)])
        live = [c for c in mine if c["status"] in ("requested", "confirmed")]
        if live:
            c = live[-1]
            st = {"requested": ("waiting for the storyteller to agree", "அனுபவசாலியின் பதிலுக்காகக் காத்திருக்கிறது"), "confirmed": ("confirmed", "உறுதி செய்யப்பட்டது")}[c["status"]]
            return self.say(f"Your call for {c['slot']} is {st[0]}.", f"{c['slot']} அழைப்பு: {st[1]}.")
        near = not ms  # nobody in this business yet: owners of the same kind of business, then anyone nearby
        if near:
            kind = catalog.kind(self.p["sector"])
            ms = [s for s in store.stories() if s["mentor"] and catalog.kind(s.get("sector")) == kind] or [s for s in store.stories() if s["mentor"]]
        ms.sort(key=lambda s: (s.get("area") != self.p.get("area"), s["id"]))
        if near:  # one from each business, so there is a choice
            ms = list({s["sector"]: s for s in ms[::-1]}.values())[::-1]
        self.s["ask"], self.s["mentors"] = "pick_mentor", [s["id"] for s in ms[:4]]
        def lab(s, l):
            o = (("still running", "நடத்துகிறார்") if s.get("outcome") == "running" else ("closed it", "மூடியவர்"))[l]
            return (f"{catalog.name(s['sector'])[l]}, " if near else "") + f"{self.at(s.get('area', 'Salem'))}, {s.get('months', '?')} {('months', 'மாதம்')[l]}, {o}"
        if near and kind == "other":
            self.say(f"Nobody in {self.biz} has offered calls yet. These people run other businesses in Salem. They can still tell you about rent, loans and finding customers.", f"{self.biz} தொழிலில் இன்னும் யாரும் முன்வரவில்லை. இவர்கள் சேலத்தில் வேறு தொழில் செய்கிறார்கள். வாடகை, கடன், வாடிக்கையாளர் பற்றிச் சொல்ல முடியும்.")
        elif near:
            self.say(f"Nobody in {self.biz} has offered calls yet. These people run something similar.", f"{self.biz} தொழிலில் இன்னும் யாரும் முன்வரவில்லை. இவர்கள் இதே போன்ற தொழில் செய்கிறார்கள்.")
        self.say("Who would you like to talk to? Names stay private until they agree.", "யாருடன் பேச விரும்புகிறீர்கள்? அவர்கள் சம்மதிக்கும் வரை பெயர் சொல்லப்படாது.",
                 [(lab(s, 0), lab(s, 1), f"story {s['id']}") for s in ms[:4]], stories=self.s["mentors"])

    def pick_mentor(self, t):
        n = numbers(t)
        if not n or n[0][0] not in self.s.get("mentors", []):
            return False
        self.s.update(ask="slot", story=n[0][0])
        d = date.today() + timedelta(1)
        opts = [f"{(d + timedelta(i)).strftime('%d %b')}, {h}" for i in (0, 1) for h in ("10 am", "6 pm")]
        self.s["slots"] = opts
        self.say("Which time suits you? The call is 15 minutes.", "எந்த நேரம் வசதி? அழைப்பு 15 நிமிடம்.", [(o, o, o) for o in opts])
        return True

    def slot(self, t):
        if t not in self.s.get("slots", []):
            return False
        self.s.update(ask="question", slot=t)
        self.say("What is the one thing you most want to ask?", "நீங்கள் கேட்க விரும்பும் முக்கியமான ஒரு கேள்வி என்ன?")
        return True

    def question(self, t):
        store.add_call(self.fid, self.s["story"], self.s["slot"], scrub(t)[:400], FEE)
        self.s["ask"] = None
        self.say(f"I've asked them for {self.s['slot']}. They earn {rs(FEE)} for the call. I'll show the answer here when they agree. (In this prototype the team arranges the call and payment by hand.)",
                 f"{self.s['slot']} நேரத்துக்குக் கேட்டுள்ளேன். அழைப்புக்கு அவர்களுக்கு {rs(FEE)} கிடைக்கும். அவர்கள் சம்மதித்ததும் இங்கே சொல்கிறேன். (இந்த மாதிரியில் அழைப்பையும் பணத்தையும் குழுவினர் நேரடியாக ஏற்பாடு செய்வார்கள்.)")
        return True

    def rating(self, t):
        n = numbers(t)
        if not n or n[0][0] not in range(1, 6):
            return False
        store.rate_call(self.fid, self.s["call"], n[0][0])
        self.s["ask"] = None
        self.say("Thank you. That helps the next founder choose.", "நன்றி. அடுத்தவர் தேர்வு செய்ய இது உதவும்.")
        return True

    # ---------- daily accounts
    def daily(self):
        b, sec = catalog.get(self.p["sector"]), self.p["sector"]
        one, price = catalog.one(sec), self.p.get("price") or b.get("price", 100)
        n = max(1, round(b.get("orders_per_day", 5)))
        ex, ta = {"tiffin": ("sold 40 meals at 60, bought rice 900, gas 200", "40 சாப்பாடு 60 ரூபாய்க்கு விற்றேன், அரிசி 900, கேஸ் 200 வாங்கினேன்"),
                  "tailoring": ("stitched 5 blouses at 200, bought thread 80", "5 பிளவுஸ் 200 ரூபாய்க்கு தைத்தேன், நூல் 80 வாங்கினேன்")}.get(
            sec, (f"sold {self.many(n, one[0])} at {price}, bought supplies 500", f"{n} {one[1]} {price} ரூபாய்க்கு விற்றேன், பொருட்கள் 500 வாங்கினேன்"))
        self.say(f"Every evening, just tell me the day in one go. For example:\n\"{ex}\"", f"தினமும் மாலையில் ஒரே பேச்சில் சொல்லுங்கள். உதாரணம்:\n\"{ta}\"",
                 [("This week", "இந்த வாரம்", "this week"), ("My menu link", "என் மெனு", "my menu link"), ("Message for customers", "வாடிக்கையாளர் செய்தி", "customer message")])

    def note(self, t):
        prices = self.p.setdefault("prices", {})
        es = ledger.parse(t, prices)
        self.finish_note(es, t)

    def finish_note(self, es, said, sure=False):
        miss = next((i for i, e in enumerate(es) if e["amount"] is None), None)
        self.s["note"] = {"es": es, "said": said}
        if miss is not None:
            e = es[miss]
            self.s["ask"], self.s["miss"] = "amount", miss
            if e["kind"] == "sale":
                return self.say(f"What price did you get for one {e['item']}?", f"ஒரு {e['item']} என்ன விலைக்கு விற்றீர்கள்?")
            return self.say(f"How much did you pay for {e['item']}?", f"{e['item']} வாங்க எவ்வளவு செலவானது?")
        prices = self.p.setdefault("prices", {})
        if not sure:
            d = ledger.doubts(es, prices, store.ledger(self.fid))
            if d:
                e, usual = d[0]
                self.s["ask"] = "sure"
                return self.say(f"I heard {rs(e['amount'])} for {e['item']}. You usually have about {rs(usual)}. Is {rs(e['amount'])} right?",
                                f"{e['item']}: {rs(e['amount'])} என்று கேட்டது. வழக்கமாக சுமார் {rs(usual)}. {rs(e['amount'])} சரியா?", [("Yes, correct", "ஆம், சரி", "yes"), ("No, I'll say it again", "இல்லை, மீண்டும் சொல்கிறேன்", "no")])
        for e in es:
            if e["kind"] == "sale" and e.get("each"):
                prices[e["item"]] = round(e["each"], 2)
        store.add_entries(self.fid, date.today().isoformat(), es, said)
        self.s.update(ask=None, note=None)
        tot = ledger.totals(es)
        sign = {"sale": "+", "expense": "−", "waste": "✗"}
        rows = "\n".join(f"{sign[e['kind']]} {e['item']}{' × %g' % e['qty'] if e['qty'] else ''}" + (f"  {rs(e['amount'])}" if e["kind"] != "waste" else self.L("  thrown away", "  வீணானது")) for e in es)
        self.say(f"Saved for today:\n{rows}\n\nLeft over from this note: {rs(tot['profit'])}", f"இன்றைய கணக்கில் சேர்த்தேன்:\n{rows}\n\nஇந்தக் குறிப்பில் மீதம்: {rs(tot['profit'])}",
                 [("Undo", "திரும்ப எடு", "undo"), ("This week", "இந்த வாரம்", "this week")])

    def amount(self, t):
        n = numbers(t)
        if not n:
            return False
        note, i = self.s["note"], self.s["miss"]
        e = note["es"][i]
        if e["kind"] == "sale":
            e["each"], e["amount"] = n[0][0], n[0][0] * (e["qty"] or 1)
        else:
            e["amount"] = n[0][0]
        self.finish_note(note["es"], note["said"])
        return True

    def sure(self, t):
        w = set(re.findall(r"[a-z]+|[\u0B80-\u0BFF]+", t.lower()))
        if w & set(YES):
            self.finish_note(self.s["note"]["es"], self.s["note"]["said"], sure=True)
        elif w & set(NO):
            self.s.update(ask=None, note=None)
            self.say("Nothing saved. Please say today's note again.", "எதுவும் சேர்க்கவில்லை. இன்றைய கணக்கை மீண்டும் சொல்லுங்கள்.")
        else:
            return False
        return True

    def undo(self):
        said = store.undo_last(self.fid)
        self.say(f"Removed: \"{said}\"" if said else "There is nothing to remove.", f"நீக்கப்பட்டது: \"{said}\"" if said else "நீக்க எதுவும் இல்லை.")

    def week(self):
        w = ledger.week(self.fid, self.p)
        if not w["days"]:
            return self.daily()
        en = f"Last 7 days ({w['days']} of 7 recorded)\nSales {rs(w['sales'])}\nSpent {rs(w['spent'])}\nLeft with you {rs(w['profit'])}"
        ta = f"கடந்த 7 நாட்கள் ({w['days']} நாள் பதிவு)\nவிற்பனை {rs(w['sales'])}\nசெலவு {rs(w['spent'])}\nஉங்களுக்கு மீதம் {rs(w['profit'])}"
        if w["before"]:
            en += f"\nThe week before: {rs(w['before']['profit'])}"
            ta += f"\nஅதற்கு முந்தைய வாரம்: {rs(w['before']['profit'])}"
        known = [i for i in w["items"] if i["profit"] is not None]
        if known:
            en += "\n\nProfit by item:\n" + "\n".join(f"• {i['item']}: {rs(i['profit'])} from {i['qty']:g}" for i in known)
            ta += "\n\nபொருள் வாரியாக லாபம்:\n" + "\n".join(f"• {i['item']}: {i['qty']:g} விற்று {rs(i['profit'])}" for i in known)
        ask = next((i["item"] for i in w["items"] if i["profit"] is None and i["qty"]), None)
        if ask:
            en += f"\n\nTell me what one {ask} costs you, like \"cost {ask} 42\", and I'll show its profit."
            ta += f"\n\nஒரு {ask} செய்ய ஆகும் செலவைச் சொல்லுங்கள், உதாரணம் \"cost {ask} 42\". அதன் லாபத்தைக் காட்டுகிறேன்."
        for i in known:
            c = self.p["costs"][i["item"]]
            pr = i["sales"] / i["qty"]
            if (pr - c) / pr < 0.25:
                sug = 5 * -(-c / 0.7 // 5)
                en += f"\n\nYour margin on {i['item']} is thin. A price near {rs(sug)} would leave 30%. Try it with a few customers first."
                ta += f"\n\n{i['item']} லாபம் மிகக் குறைவு. {rs(sug)} விலை வைத்தால் 30% மிஞ்சும். முதலில் சிலரிடம் முயன்று பாருங்கள்."
        if w["waste"]:
            en += f"\n\nThrown away: about {rs(w['waste'])}. Cook only for orders you already have."
            ta += f"\n\nவீணானது: சுமார் {rs(w['waste'])}. ஆர்டர் உள்ளவற்றை மட்டும் தயாரியுங்கள்."
        ids = []
        if w["falling"]:
            closed = [s for s in store.stories(sector=self.p["sector"]) if s.get("outcome") == "closed" and s.get("lesson")]
            en += "\n\nWarning: your profit fell by more than a quarter. Look at what these people say they would do differently."
            ta += "\n\nஎச்சரிக்கை: லாபம் கால் பங்குக்கும் மேல் குறைந்துள்ளது. இவர்களின் அனுபவத்தைப் பாருங்கள்."
            ids = [s["id"] for s in closed[:3]]
        self.say(en, ta, [("Loan file", "கடன் கோப்பு", "loan file"), ("Message for customers", "வாடிக்கையாளர் செய்தி", "customer message")], stories=ids,
                 why=[self.L("Includes practice entries, not real sales.", "இதில் பயிற்சிக் கணக்குகள் உள்ளன; உண்மை விற்பனை அல்ல.")] if w["demo"] else [])

    def menu(self):
        if not self.p.get("prices"):
            return self.say("Your menu fills itself from your sales notes. Tell me one sale first, like \"sold 10 meals at 60\".", "உங்கள் விற்பனைக் குறிப்புகளிலிருந்து மெனு தானாக உருவாகும். முதலில் ஒரு விற்பனையைச் சொல்லுங்கள்: \"10 சாப்பாடு 60 ரூபாய்க்கு விற்றேன்\".")
        self.p.setdefault("menu_slug", secrets.token_urlsafe(6))
        self.say("Your menu page is ready. Anyone with the link can see your items and prices, nothing else. Say \"shop name Meena Tiffin\" to name it.",
                 "உங்கள் மெனு பக்கம் தயார். இணைப்பு உள்ளவர்கள் பொருட்களையும் விலையையும் மட்டும் பார்க்கலாம். கடைக்குப் பெயர் வைக்க \"shop name Meena Tiffin\" என்று சொல்லுங்கள்.",
                 links=[{"label": self.L("Open my menu", "என் மெனு"), "url": f"/m/{self.p['menu_slug']}"}])

    def message(self):
        shop = self.p.get("shop") or self.L("Our shop", "எங்கள் கடை")
        its = ", ".join(f"{k} {rs(v)}" for k, v in list(self.p.get("prices", {}).items())[:3]) or self.biz
        self.say(f"Here is a message you can copy to your regular customers:\n\n\"Vanakkam! {shop} is open tomorrow. {its}. Reply with your order before 8 tonight and we will keep it ready for you. Thank you!\"",
                 f"வழக்கமான வாடிக்கையாளர்களுக்கு இதை அனுப்பலாம்:\n\n\"வணக்கம்! {shop} நாளை திறந்திருக்கும். {its}. இன்று இரவு 8 மணிக்குள் உங்கள் ஆர்டரை அனுப்பினால் தயாராக வைத்திருப்போம். நன்றி!\"",
                 [("My menu link", "என் மெனு", "my menu link")])

    def loanfile(self):
        d = ledger.record_days(self.fid)
        if d < 60:
            return self.say(f"Days recorded so far: {d}. Banks want to see steady income, so keep going to at least 60 days and I'll make your file.",
                            f"உங்களிடம் {d} நாள் பதிவு உள்ளது. வங்கிகள் சீரான வருமானத்தைப் பார்க்கும். குறைந்தது 60 நாள் வரை தொடருங்கள், கோப்பு தயார் செய்கிறேன்.",
                            [("Load 90 practice days", "90 பயிற்சி நாட்கள் சேர்", "load practice days")])
        ms = ledger.months(self.fid)
        avg = sum(m["profit"] for m in ms) / max(1, sum(m["days"] for m in ms)) * advice.DAYS
        self.say(f"You have {d} days of records. A usual month leaves you about {rs(avg)}. A repayment above {rs(avg * 0.4)} a month would be risky for you.\n\nYour file shows only what you recorded, so a bank may also ask for bank or UPI statements.",
                 f"உங்களிடம் {d} நாள் பதிவு உள்ளது. ஒரு மாதத்தில் சுமார் {rs(avg)} மிஞ்சுகிறது. மாதம் {rs(avg * 0.4)} க்கு மேல் தவணை கட்டுவது ஆபத்து.\n\nநீங்கள் சொன்ன கணக்கு மட்டுமே கோப்பில் உள்ளது. வங்கி அல்லது UPI அறிக்கையையும் வங்கி கேட்கலாம்.",
                 [("Practise the bank interview", "வங்கி நேர்காணல் பயிற்சி", "bank interview")], links=[{"label": self.L("Open my loan file", "என் கடன் கோப்பு"), "url": "/loan-file"}])

    # ---------- bank interview: checks each answer against the founder's own plan
    def interview(self):
        self.s.update(ask="bank", bank=0, score=[])
        self.bank_q()

    BANK = [("How much money do you need, and what will you buy with it?", "எவ்வளவு பணம் தேவை? அதில் என்ன வாங்குவீர்கள்?"),
            ("How much will you sell in a day, and at what price?", "ஒரு நாளைக்கு எவ்வளவு விற்பீர்கள்? என்ன விலைக்கு?"),
            ("How much can you repay every month?", "மாதம் எவ்வளவு திருப்பிக் கட்ட முடியும்?"),
            ("What will you do if sales fall for a month?", "ஒரு மாதம் விற்பனை குறைந்தால் என்ன செய்வீர்கள்?")]

    def bank_q(self):
        i = self.s["bank"]
        self.say(f"Bank officer, question {i + 1} of {len(self.BANK)}: {self.BANK[i][0]}", f"வங்கி அதிகாரி, கேள்வி {i + 1}/{len(self.BANK)}: {self.BANK[i][1]}")

    def bank(self, t):
        i, ns, m, plan = self.s["bank"], [n[0] for n in numbers(t)], advice.money(self.p), advice.unit_plan(self.p)
        good, en, ta = True, "Good, that is clear.", "நன்று, தெளிவாக உள்ளது."
        if i < 3 and not ns:
            good, en, ta = False, "Say a number. An officer can't approve \"some money\".", "ஒரு தொகையைச் சொல்லுங்கள். எண் இல்லாமல் அதிகாரி முடிவு செய்ய முடியாது."
        elif i == 0 and m and m["gap"] and not 0.5 <= max(ns) / m["gap"] <= 2 and not 0.5 <= max(ns) / m["need"] <= 2:
            good, en, ta = False, f"Your plan says you need {rs(m['gap'])}. Be ready to explain why this is different.", f"உங்கள் திட்டத்தில் தேவை {rs(m['gap'])}. ஏன் வேறுபடுகிறது என்று சொல்லத் தயாராக இருங்கள்."
        elif i == 0 and len(re.findall(r"\w+", t)) < 5:
            good, en, ta = False, "Also say what you will buy, item by item.", "என்னென்ன வாங்குவீர்கள் என்பதையும் ஒவ்வொன்றாகச் சொல்லுங்கள்."
        elif i == 1 and plan and max(ns) < plan["cover"]:
            good, en, ta = False, f"That won't cover your rent. You need at least {plan['cover']} a day.", f"இது வாடகைக்குப் போதாது. ஒரு நாளைக்குக் குறைந்தது {plan['cover']} தேவை."
        elif i == 1 and len(ns) < 2:
            good, en, ta = False, "Say both: how many, and the price of one.", "எத்தனை, ஒன்றின் விலை என்ன, இரண்டையும் சொல்லுங்கள்."
        elif i == 2 and m and m["gap"] and max(ns) < m["emi"]:
            good, en, ta = False, f"Repayment may be around {rs(m['emi'])} a month. Ask for a smaller loan or a longer time.", f"தவணை மாதம் சுமார் {rs(m['emi'])} ஆகலாம். குறைந்த கடன் அல்லது அதிக காலம் கேளுங்கள்."
        elif i == 3 and len(t) < 20:
            good, en, ta = False, "Give one real plan, such as savings for one month, or fewer items on the menu.", "ஒரு உண்மையான திட்டம் சொல்லுங்கள்: ஒரு மாத சேமிப்பு, அல்லது மெனுவைக் குறைப்பது போல."
        self.s["score"].append(good)
        self.say(en, ta)
        self.s["bank"] += 1
        if self.s["bank"] < len(self.BANK):
            self.bank_q()
        else:
            n = sum(self.s["score"])
            self.s["ask"] = None
            self.say(f"{n} of {len(self.BANK)} answers were ready for the bank. " + ("You are well prepared." if n == len(self.BANK) else "Practise once more with the tips above."),
                     f"{len(self.BANK)} கேள்விகளில் {n} பதில்கள் தயார். " + ("நன்றாகத் தயாராகிவிட்டீர்கள்." if n == len(self.BANK) else "மேலே உள்ள குறிப்புகளுடன் மீண்டும் பயிற்சி செய்யுங்கள்."),
                     [("Try again", "மீண்டும்", "bank interview"), ("My steps", "என் படிகள்", "steps")])
        return True

    # ---------- a business that closes teaches the next one
    EXIT = [("How long did you run it, and where?", "எவ்வளவு காலம், எங்கே நடத்தினீர்கள்?"),
            ("How much did you start with, and what was the rent?", "எவ்வளவு பணத்தில் தொடங்கினீர்கள்? வாடகை எவ்வளவு?"),
            ("What went wrong?", "என்ன தவறாகப் போனது?"),
            ("What would you tell someone starting the same business?", "இதே தொழில் தொடங்குபவருக்கு என்ன சொல்வீர்கள்?")]

    def close(self):
        self.s.update(ask="exit", exit=[])
        self.say("I'm sorry. Closing is hard, and it isn't wasted: what you learnt can save someone else. Four short questions, and you can stop any time by saying \"steps\".\n\n" + self.EXIT[0][0],
                 "வருந்துகிறேன். மூடுவது கடினம். ஆனால் உங்கள் அனுபவம் வேறொருவரைக் காப்பாற்றும். நான்கு சிறிய கேள்விகள். நிறுத்த \"steps\" என்று சொல்லுங்கள்.\n\n" + self.EXIT[0][1])

    def exit(self, t):
        a = self.s["exit"]
        a.append(scrub(t.strip()))
        if len(a) < len(self.EXIT):
            self.say(*self.EXIT[len(a)])
            return True
        dot = lambda x: x if x[-1:] in ".!?" else x + "."
        ta = self.p.get("lang") == "ta"
        when = f"I closed my {catalog.name(self.p['sector'])[0]} business. {dot(a[0])}" if not ta else f"{catalog.name(self.p['sector'])[1]} கடையை மூடிவிட்டேன். {dot(a[0])}"
        nums = numbers(a[1])
        body = dot(a[1])
        if len(nums) == 2 and not has(a[1], ["rent", "வாடகை"]):  # bare "30000 and 4000", in the order asked
            body = f"I started with {nums[0][0]}. Rent was {nums[1][0]}." if not ta else f"{nums[0][0]} ரூபாய் முதலீடு. வாடகை {nums[1][0]} ரூபாய்."
        text = f"{when} {body} {dot(a[2])} " + ("என் அறிவுரை: " if ta else "My advice is: ") + dot(a[3])
        rec = extract_with_claude(text) or extract(text)
        rec.setdefault("months", None)
        if rec["months"] is None:
            mo = re.search(r"(\d+)\s*(year|month|வருட|மாத)", a[0].lower())
            if mo:
                rec["months"] = {"value": int(mo[1]) * (12 if mo[2] in ("year", "வருட") else 1), "evidence": a[0]}
            else:
                del rec["months"]
        self.s["draft"] = {"text": text, "record": rec}
        self.s["ask"] = "exit_ok"
        shown = ", ".join(f"{k}: {v['value'] if not isinstance(v['value'], list) else '/'.join(v['value'])}" for k, v in rec.items() if k != "lesson")
        qs = "; ".join(f"{d['field']} {d['value']}: {d['problem']}" for d in check(rec, advice.usual(self.p['sector'])) if d["value"] is not None)
        self.say(f"This is what I understood:\n{shown}" + (f"\n\nPlease check: {qs}" if qs else "") + "\n\nMay I share this, without your name, after our team reads it?",
                 f"நான் புரிந்துகொண்டது:\n{shown}" + (f"\n\nசரிபாருங்கள்: {qs}" if qs else "") + "\n\nகுழுவினர் படித்த பிறகு, உங்கள் பெயர் இல்லாமல் இதைப் பகிரலாமா?", [("Yes, share it", "ஆம், பகிரலாம்", "yes"), ("No", "வேண்டாம்", "no")])
        return True

    def exit_ok(self, t):
        w = set(re.findall(r"[a-z]+|[\u0B80-\u0BFF]+", t.lower()))
        if not w & set(YES + NO):
            return False
        d = self.s.pop("draft")
        self.s["ask"] = None
        if w & set(NO):
            self.say("I've thrown it away. Nothing was shared.", "அதை நீக்கிவிட்டேன். எதுவும் பகிரப்படவில்லை.")
        else:
            store.add_story(d["text"], d["record"], "exit interview", owner=self.fid)
            self.say("Thank you. Someone in your town will do better because of you.", "நன்றி. உங்கள் ஊரில் ஒருவர் உங்களால் நன்றாகச் செய்வார்.")
        return True

    # ---------- small facts said at any time
    def facts(self, t):
        low, ns = t.lower(), numbers(t)
        m = re.match(r"\s*shop name\s+(.{2,40})$", t, re.I)
        if m:
            self.p["shop"] = m[1].strip()
            self.say(f"Your shop is now called {self.p['shop']}.", f"உங்கள் கடையின் பெயர் {self.p['shop']}.", [("My menu link", "என் மெனு", "my menu link")])
            return True
        m = re.match(r"\s*cost\s+([a-z\u0B80-\u0BFF]+)\s", low)
        if m and ns and m[1] not in ("is", "price"):
            self.p.setdefault("costs", {})[ledger.SAME.get(m[1], m[1])] = ns[0][0]
            self.say(f"Noted: one {m[1]} costs you {rs(ns[0][0])}.", f"குறித்தேன்: ஒரு {m[1]} செலவு {rs(ns[0][0])}.", [("This week", "இந்த வாரம்", "this week")])
            return True
        for key, rx in (("price", r"(my price|என் விலை)"), ("unit_cost", r"(my cost|என் செலவு)"), ("rent", r"(my rent|என் வாடகை)"), ("need", r"(i need|எனக்கு.*தேவை)"), ("savings", r"(i have|my savings|என்னிடம்)")):
            if re.search(rx, low) and ns:
                self.p[key] = ns[0][0]
                if key == "rent":
                    self.p["home"] = False
                (self.money if key in ("need", "savings") else self.idea)()
                return True
        m = re.search(r"my area is|என் பகுதி", low)
        area = next((a for a, w in AREAS.items() if has(t, w)), None)
        if m and area:
            self.p.update(area=area, home=False)
            self.idea()
            return True
        return False

    def practice(self):
        """90 days of clearly marked practice entries, so the reports can be tried."""
        if any(r["demo"] for r in store.ledger(self.fid)):
            return self.say("Practice days are already loaded.", "பயிற்சி நாட்கள் ஏற்கனவே உள்ளன.")
        item = catalog.one(self.p["sector"])[0]
        plan = advice.unit_plan(self.p) or {"price": 60, "cost": 40}
        n = max(1, round(catalog.get(self.p["sector"]).get("orders_per_day", 5)))
        rows = []
        for d in range(90, 0, -1):
            day = date.today() - timedelta(d)
            if day.weekday() == 6:
                continue
            q = max(1, n + (d * 7) % 5 - 2)
            rows += [{"day": day.isoformat(), "kind": "sale", "item": item, "qty": q, "amount": q * plan["price"]},
                     {"day": day.isoformat(), "kind": "expense", "item": "supplies", "amount": round(q * plan["cost"] * (0.95 + (d % 3) * 0.05))}]
        store.add_entries(self.fid, None, rows, "practice", demo=1)
        self.p.setdefault("prices", {}).setdefault(item, plan["price"])
        self.say("Added practice entries for the last 90 days. They are marked as practice everywhere, including the loan file.",
                 "கடந்த 90 நாட்களுக்குப் பயிற்சிக் கணக்குகள் சேர்த்தேன். கடன் கோப்பு உட்பட எல்லா இடத்திலும் பயிற்சி என்று குறிக்கப்படும்.", [("This week", "இந்த வாரம்", "this week"), ("Loan file", "கடன் கோப்பு", "loan file")])

    # ---------- what to do with one message
    def handle(self, t):
        low = t.lower().strip()
        lang = {"english": "en", "tamil": "ta", "தமிழ்": "ta"}.get(low)
        if lang:
            self.p["lang"] = lang
            first = self.s.pop("first", None)
            if first:
                return self.join(first)
            return self.ask() if self.s.get("ask") in self.ASK or not self.joined else self.steps()
        if "lang" not in self.p:
            if not re.search(r"[\u0B80-\u0BFF]", t):
                if len(t.split()) > 1 or catalog.find(t):
                    self.s["first"] = t  # answered as soon as the language is known
                return self.out.append({"text": "வணக்கம்! Welcome to Anubhav.\nஎந்த மொழியில் பேசலாம்? Which language shall we use?",
                                        "chips": [{"label": "தமிழ்", "send": "தமிழ்"}, {"label": "English", "send": "English"}]})
            self.p["lang"] = "ta"
            return self.join(t) if len(t.split()) > 1 or catalog.find(t) else self.ask()
        if any(w in low for w in FORGET):
            self.s["ask"] = "forget"
            return self.say("This deletes your profile, accounts and call requests for good. Shall I delete them?", "உங்கள் விவரம், கணக்கு, அழைப்புகள் நிரந்தரமாக அழிக்கப்படும். அழிக்கலாமா?", [("Yes, delete", "ஆம், அழி", "yes"), ("No", "வேண்டாம்", "no")])
        if DESPAIR.search(t):
            return self.say("I'm really sorry you are feeling this much pain. You matter more than any shop, loan or money.\n\nPlease talk to someone now. Tele-MANAS is free, day and night, and speaks Tamil: call 14416. If you are in danger, call 112. If you can, sit with a person you trust and tell them what you told me.\n\nI am only a computer program, so I can't give the help you deserve. Money problems can be worked out later, step by step.",
                            "நீங்கள் இவ்வளவு வேதனையில் இருப்பது மிகவும் வருத்தமாக இருக்கிறது. எந்தக் கடையையும், கடனையும், பணத்தையும் விட நீங்கள் முக்கியம்.\n\nதயவுசெய்து இப்போதே ஒருவரிடம் பேசுங்கள். டெலி-மானஸ் இலவசம், இரவும் பகலும் தமிழில் பேசுவார்கள்: 14416. ஆபத்தில் இருந்தால் 112 அழையுங்கள். நம்பும் ஒருவருடன் உட்கார்ந்து, என்னிடம் சொன்னதை அவரிடம் சொல்லுங்கள்.\n\nநான் ஒரு கணினி நிரல் மட்டுமே. உங்களுக்குத் தேவையான உதவியை என்னால் தர முடியாது. பணப் பிரச்சனையைப் பிறகு படிப்படியாகச் சரிசெய்யலாம்.")
        ask = self.s.get("ask")
        if ask == "forget":
            self.s["ask"] = None
            if set(re.findall(r"[a-z]+|[\u0B80-\u0BFF]+", low)) & set(YES):
                self.gone = True
                return self.say("Deleted. You can start again any time.", "அழிக்கப்பட்டது. எப்போது வேண்டுமானாலும் மீண்டும் தொடங்கலாம்.")
            return self.say("Nothing was deleted.", "எதுவும் அழிக்கப்படவில்லை.")
        if BANNED.search(t) and ask not in ("question", "exit"):
            self.refuse()
            return None if self.joined else self.ask()
        if not self.joined:
            return self.join(t)
        if ask and low not in COMMANDS:
            if getattr(self, ask)(t):
                return
            if not is_question(t) and not ledger.looks_like(t) and len(t.split()) < 3 and not self.intent(low):
                return self.say("Sorry, I didn't catch that. Please tap an option or say it again. To leave this, say \"steps\".", "மன்னிக்கவும், புரியவில்லை. ஒன்றைத் தொடுங்கள் அல்லது மீண்டும் சொல்லுங்கள். வெளியேற \"steps\" என்று சொல்லுங்கள்.")
        self.s["ask"] = None
        self.route(t)

    def own_money(self, t):
        """'I want to open a studio with 2 lakh' already says how much they have. Rent, loans and prices are not savings."""
        ns = [n[0] for n in numbers(t) if 1000 <= n[0] <= 5000000]
        if len(ns) == 1 and not re.search(r"(?<![a-z])(rent|loan|borrow|need|cost|price|salary|earn|a month|per month)|வாடகை|கடன்|தேவை|விலை|செலவு", t.lower()):
            self.p["savings"] = ns[0]

    def join(self, t):
        """The first few questions. Whatever else is asked on the way gets its answer, then the same question comes again."""
        ask = next((f for f in self.ASK if f not in self.p), None)
        if not ask:
            return self.route(t)
        low, q = t.lower().strip(), is_question(t)
        if low in ("steps", "help", "hi", "hello", "வணக்கம்", "vanakkam"):
            return self.ask()
        if low == "help me choose" or (ask == "sector" and UNSURE.match(t)):
            self.which()
            return self.ask()
        if CLOCK.search(t):
            self.reply_to(t)
            return self.ask()
        if HOWTO.search(low) and not MONEYWISE.search(low) and self.from_ai(t):
            return self.ask()
        k, sure = understand.guess(t)[0]
        if ask == "sector":
            named = catalog.mentioned(t)
            if len(named) > 1 and k == "compare":
                self.topic("compare", t)
            elif named:
                self.p["sector"] = named[0]
                area = next((a for a, w in AREAS.items() if has(t, w)), None)
                if area and not q:
                    self.p.update(area=area, home=False)
                if not q:
                    self.own_money(t)
                if q and sure >= understand.SURE:
                    self.topic(k, t)
            elif arithmetic(t) is not None or (q and k not in ("start", "idea")) or (sure >= 0.5 and k not in ("start", "idea", "buy", "training", "online")):
                self.reply_to(t)
                return self.join_after_answer()
            else:
                name = custom_name(t)
                if not name and k != "which" and len(t.split()) > 1 and self.from_ai(t):
                    return self.ask()
                if not name:
                    self.which()
                    return self.ask()
                self.p["sector"] = name
                area = next((a for a, w in AREAS.items() if has(t, w)), None)
                if area:
                    self.p.update(area=area, home=False)
                self.own_money(t)
                self.say(f"I have no stories for {name} yet, so I won't guess how others did. I can still help: we'll use your own price and cost for the target, and I know the areas, loans and registration.",
                         f"{name} தொழிலுக்கு இன்னும் அனுபவங்கள் இல்லை. மற்றவர்கள் எப்படிச் செய்தார்கள் என்று ஊகிக்க மாட்டேன். ஆனால் உதவ முடியும்: இலக்குக்கு உங்கள் விலையும் செலவும் போதும். பகுதிகள், கடன், பதிவு எனக்குத் தெரியும்.")
            return self.ask()
        if not q and self.answer(ask, t):
            return self.ask()
        if ask == "area" and not q and len(t.split()) <= 3 and not (sure >= 0.5 and k not in ("outside", "place")):
            self.p.update(area=None, home=False)
            if not UNSURE.match(t):
                self.say(f"I don't have map figures for {t.strip()}. I'll use figures for the whole of Salem, and you can put in your own rent.", f"{t.strip()} பகுதிக்கு வரைபட எண்கள் என்னிடம் இல்லை. சேலம் முழுவதுக்கான எண்களைப் பயன்படுத்துகிறேன். உங்கள் வாடகையை நீங்களே சொல்லலாம்.")
            return self.ask()
        if q or arithmetic(t) is not None or (sure >= understand.SURE and len(t.split()) > 2):
            self.reply_to(t)
            return self.join_after_answer()
        else:
            self.say(*{"savings": ("I didn't catch that. Any rough amount is fine, like 20000. Say 0 if you have nothing saved yet.", "புரியவில்லை. தோராயமான தொகை போதும், உதாரணம் 20000. சேமிப்பு இல்லை என்றால் 0 என்று சொல்லுங்கள்."),
                       "area": ("I didn't catch that. Name an area, or say \"not decided\".", "புரியவில்லை. பகுதியைச் சொல்லுங்கள், அல்லது \"முடிவு செய்யவில்லை\" என்று சொல்லுங்கள்.")}.get(
                ask, ("I didn't catch that. Please say yes, no or skip.", "புரியவில்லை. ஆம், இல்லை அல்லது தவிர் என்று சொல்லுங்கள்.")))
        self.ask()

    def intent(self, low):
        return next((k for k, ws in INTENTS if any(re.search(rf"(?<![a-z]){re.escape(w)}" + ("(?![a-z])" if len(w) < 4 else ""), low) for w in ws)), None)

    def do(self, intent, t):
        if intent in ("idea", "place", "money") and intent not in self.p.setdefault("seen", []):
            self.p["seen"].append(intent)
        return self.register(t) if intent == "register" else getattr(self, intent)()

    def route(self, t):
        """A founder who has joined: commands, then facts and accounts, then questions."""
        low, q = t.lower().strip(), is_question(t)
        if low in COMMANDS:
            return self.do(COMMANDS[low], t)
        if low == "load practice days":
            return self.practice()
        m = re.fullmatch(r"(?:change|switch) my (?:business|plan) to (.+)", low)
        if m:
            new = m[1] if m[1] in catalog.ALL else catalog.find(m[1]) or custom_name(m[1])
            if new:
                for k in ("price", "unit_cost", "need", "rent"):
                    self.p.pop(k, None)
                self.p["sector"] = new
                self.say(f"Your plan is now for {self.biz}.", f"உங்கள் திட்டம் இப்போது {self.biz}.")
                return self.steps()
        if re.search(r"(?<![a-z])(udyam|fssai|gst|trade|permit)(?![a-z])", low) and has(low, DONE + APPLIED) and not q:
            return self.register(t)
        if not q and self.facts(t):
            return
        if ledger.looks_like(t) and not q and not CLOSING.search(t):
            return self.note(t)
        if CLOSING.search(t) and not q:
            return self.close()
        self.reply_to(t)

    def reply_to(self, t):
        """A question, or anything else in free words. Always says something useful."""
        low, n = t.lower().strip(), arithmetic(t)
        if n is not None:
            return self.say(f"{t.strip(' =?')} = {n:,.2f}".replace(".00", ""), f"{t.strip(' =?')} = {n:,.2f}".replace(".00", ""))
        if CLOCK.search(t):
            now = datetime.now()
            return self.say(f"It is {now:%I:%M %p} on {now:%A, %d %B %Y}.".replace("is 0", "is "), f"இப்போது நேரம் {now:%H:%M}, தேதி {now:%d-%m-%Y}.")
        if HOWTO.search(low) and not MONEYWISE.search(low) and self.from_ai(t):
            return  # how to do the work itself, not a question about running that business
        if FOLLOW.search(t) and self.last_ai() and self.from_ai(t):
            return
        named = [b for b in catalog.mentioned(t) if b != self.p.get("sector")]
        if re.match(r"(what is|what's|whats|what are|what does|explain|define|meaning of)\b", low) or re.search(r"என்றால் என்ன|na enna", low):
            if len(t.split()) <= 5 and not re.search(r"\bmy\b|\bthis\b", low) and any(re.search(x[0], low, re.I) for x in TERMS):
                return self.terms(t)
        kind = next((k for k, w in QUESTIONS if re.search(w, low)), None)
        if kind:
            return self.topic(kind, t)
        tamil = bool(re.search(r"[\u0B80-\u0BFF]", t))
        intent = self.intent(low) if self.joined else None
        if intent and not named and len(t.split()) <= (2 if tamil else 1):
            return self.do(intent, t)
        k, sure = understand.guess(t)[0]
        if k == "close" and not CLOSING.search(t):
            k, sure = "risk", sure if sure >= 0.5 else 0
        if k == "other" and (named or sure < 0.5):
            sure = 0
        if len(set(catalog.mentioned(t))) > 1 and is_question(t) and k in ("earn", "idea", "which", "money", "start", "expand"):
            return self.topic("compare", t)
        if sure < 0.5 and k not in ("other", "emi", "compare") and not named and local_ai.ready() and self.from_ai(t):
            return  # a ready answer that may not fit is worse than one written for the question
        if sure >= understand.SURE:
            self.topic(k, t)
            more = self.closest(t, skip=(k,)) if sure < 0.5 and not named and k not in ("hello", "thanks", "interview", "close", "mentor") else []
            if more:
                self.say("If you meant something else, tap here:", "வேறு ஏதாவது கேட்டிருந்தால் இங்கே தொடுங்கள்:", more)
            return
        if intent and not named and not is_question(t):
            return self.do(intent, t)
        if named:
            return self.topic("idea" if is_question(t) else "start", t)
        if not self.new_kind(low):
            self.unsure(t)

    def join_after_answer(self):
        """Buttons that go with the last answer must stay on screen, so the next question waits for the next message."""
        if self.offered:
            self.s["ask"] = next((f for f in self.ASK if f not in self.p), None)
        else:
            self.ask()

    def new_kind(self, low):
        """'what about a pottery studio': a business that is not in the list, named while planning another one."""
        m = re.search(r"\b(?:what|how) about (?:an? |the )?(.+)|\b(?:start|open|run|do) (?:an? )?(.+)", low)
        name = m and custom_name(re.sub(r"\b(instead|also|then|now)\b", "", m[1] or m[2]))
        if not name or len(name.split()) > 4 or name == self.p.get("sector") or len(name.split()) < 2 or re.search(r"\b(my|your|this|that|other|another|same)\b", low) or not re.search(
                r"\b(shop|store|studio|business|services?|cent(?:re|er)|stall|farm(?:ing)?|agency|clinic|company|making|rental|parlou?r|school|works?)$", name):
            return False
        self.say(f"I have no stories for {name}, so I won't guess how others did. I can still plan it with you: your own price and cost give the target, and I know the areas, loans and registration.\n\nBefore spending, visit two people who already do it, and ask their price, their cost and their slow months.",
                 f"{name} தொழிலுக்கு அனுபவங்கள் இல்லை. மற்றவர்கள் எப்படிச் செய்தார்கள் என்று ஊகிக்க மாட்டேன். ஆனால் திட்டமிட உதவுவேன்: உங்கள் விலையும் செலவும் இலக்கைத் தரும்; இடம், கடன், பதிவு எனக்குத் தெரியும்.\n\nபணம் போடும் முன், அதைச் செய்யும் இருவரைப் பார்த்து விலை, செலவு, விற்பனை குறையும் மாதங்களைக் கேளுங்கள்.",
                 [(f"Plan for {name}", f"{name} திட்டம்", f"change my business to {name}")] if self.joined else [])
        return True


def reply(fid, text, wait=False):
    """wait=True holds the reply until the free AI has finished (WhatsApp cannot show words as they come)."""
    text = (text or "").strip()[:2000]
    k = Talk(fid)
    k.gone = False
    k.handle(text)
    if k.gone:
        store.forget(fid)
        return k.out
    said = k.out[-1] if k.out else {}
    if k.joined and local_ai.ready() and said.get("stories") and not said.get("ai"):
        said["chips"] = [{"label": k.L("Explain simply", "எளிமையாக விளக்கு"), "send": "explain simply"}, *said.get("chips", [])]
    store.save(fid, k.p, k.s)
    store.log(fid, "me", {"text": scrub(text)})
    for m in k.out:
        messages, check = m.pop("_ask", None) or (None, None)
        if not messages:
            store.log(fid, "bot", m)
            continue
        m["why"] = [k.L("Written by a small free AI on this computer. It can be wrong. Check it before you act.", "இந்தக் கணினியில் உள்ள சிறிய இலவச AI எழுதியது. தவறாக இருக்கலாம். செயல்படும் முன் சரிபாருங்கள்.")]
        ticket, clean, over = secrets.token_urlsafe(16), dict(m), threading.Event()
        row = store.log(fid, "bot", {**m, "ticket": ticket})

        def done(answer, row=row, clean=clean, over=over, sorry=k.L(*SORRY)):
            clean["text"] = answer or sorry
            store.amend(row, fid, clean)
            over.set()
        local_ai.begin(ticket, fid, messages, done, check)
        if wait:
            over.wait(170)
            m["text"] = clean["text"] or k.L(*SORRY)
        else:
            m["ticket"] = ticket
    return k.out
