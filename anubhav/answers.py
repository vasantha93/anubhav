"""Answers to questions. understand.py picks the topic; this file finds or works out the reply.

Written answers live in data/topics.txt. Everything with a number in it is worked out here from the founder's plan,
the stories, or the rough figures in data/businesses.json, and says which of these it used.
"""
import ast
import operator
import re

from . import advice, catalog, claude_layer, local_ai, store, understand
from .extract import AREAS, has, numbers, scrub

QUESTION = re.compile(
    r"\?|(?<![a-z])(how|what|whats|which|why|when|where|who|whom|can i|can you|can we|could|should|shall|is it|is there|is this|is my|are there|are you|do i|do you|do we|does|did|will|"
    r"tell me|suggest|recommend|explain|compare|help me|give me|show me|teach me|"
    r"enna|ennu|eppadi|epdi|yeppadi|evlo|evvalavu|evalo|enga|enge|yen|entha|endha|ethu|edhu|yaar|yaaru|mudiyuma|venuma|kidaikuma|kidaikkuma|panlama|pannalama|sollu|sollunga)(?![a-z])"
    r"|^\s*(is|are|am|do) |என்ன|எப்படி|எவ்வளவு|எங்கே|எங்கு|ஏன்|எது|எந்த|எத்தனை|எப்போது|யார்|சொல்லுங்கள்|சொல்லு|[\u0B80-\u0BFF]ா\s*[?.]?\s*$", re.I)
UNSURE = re.compile(r"^\W*((i am |i'm |im )?(not sure|confused)|(i )?(don'?t|dont|do not) (really )?know.*|no idea|hm+|um+|any(thing)?|nothing|help|தெரியவில்லை|தெரியல|theriyala|theriyathu|குழப்பம்.*)\W*$", re.I)
BANNED = re.compile(r"(?<![a-z])(ganja|cocaine|weed shop|drugs|guns?|pistols?|weapons?|bombs?|betting|gambling|casino|lottery|smuggling|counterfeit|"
                    r"fake (notes?|currency|brands?|products?|certificates?|medicines?)|duplicate (brands?|products?)|liquor|arrack|alcohol|wine shop|brothel|prostitution)(?![a-z])|கஞ்சா|சாராயம்|லாட்டரி|சூதாட்ட|மதுக்கடை|கள்ள நோட்டு", re.I)
FOLLOW = re.compile(r"^\s*(tell me more|more|more details?|explain more|explain (?:it|that)(?: again| more| simply)?|why|why is that|how|how so|go on|continue|then|and then|give (?:me )?(?:an )?example|example|innum sollu|இன்னும் சொல்(?:லு|லுங்கள்)?|மேலும் சொல்(?:லு|லுங்கள்)?|ஏன்|எப்படி|உதாரணம்)\s*[?.!]*\s*$", re.I)
NEEDS_BUSINESS = {"start", "idea", "earn", "money", "buy", "risk", "place", "register"}
AFTER_JOINING = {"mentor", "week", "daily", "interview", "loanfile", "report", "message", "menu", "close"}
STORY_REASON = {"credit": "credit given", "rent": "rent rise", "rivals": "competition", "waste": "wastage", "moneylender": "costly borrowing", "season": "seasonal demand"}
KIND = {"food": ("Food", "உணவு"), "retail": ("Shops", "கடைகள்"), "beauty": ("Beauty and fitness", "அழகு, உடற்பயிற்சி"), "repair": ("Repair", "பழுதுபார்ப்பு"), "service": ("Services", "சேவைகள்"),
        "office": ("Office and events", "அலுவலகம், விழா"), "teach": ("Teaching and care", "கற்பித்தல், பராமரிப்பு"), "make": ("Making things", "தயாரிப்பு"), "farm": ("Farming", "பண்ணை")}
TERMS = [
    (r"break.?even|சமநிலை", "Break-even", "the number of sales that just pays all your costs. Below it you lose money, above it you keep some.", "எல்லாச் செலவையும் சரியாக ஈடுகட்டும் விற்பனை அளவு. அதற்குக் கீழே நஷ்டம், மேலே லாபம்."),
    (r"margin|லாப வரம்பு", "Margin", "what is left from one sale after its own cost. Sell at ₹60, cost ₹40: the margin is ₹20, which is 33%.", "ஒரு விற்பனையில் அதன் செலவு போக மிஞ்சுவது. ₹60-க்கு விற்று ₹40 செலவானால் ₹20, அதாவது 33%."),
    (r"working capital|நடைமுறை மூலதனம்", "Working capital", "the money that keeps the shop running day to day: stock, wages and bills, before customers pay you.", "வாடிக்கையாளர் பணம் தரும் முன் சரக்கு, சம்பளம், பில் ஆகியவற்றுக்குத் தேவையான அன்றாடப் பணம்."),
    (r"turnover|revenue|விற்றுமுதல்", "Turnover", "your total sales before any cost is taken out. It is not your profit.", "செலவு கழிக்கும் முன் உள்ள மொத்த விற்பனை. இது லாபம் அல்ல."),
    (r"subsid|மானியம்", "Subsidy", "the part of a project's cost that the government pays if you meet the conditions. You still need your own share and usually a bank loan.", "நிபந்தனைகளுக்கு உட்பட்டால் திட்டச் செலவில் அரசு தரும் பங்கு. உங்கள் பங்கும் பெரும்பாலும் வங்கிக் கடனும் தேவை."),
    (r"\bshg|self.?help|சுய உதவி|மகளிர் குழு", "SHG (self-help group)", "a small local group, mostly women, that saves together and lends to its members. Banks also lend to the group.", "சேர்ந்து சேமித்து உறுப்பினர்களுக்குக் கடன் தரும் சிறு குழு. வங்கிகளும் குழுவுக்குக் கடன் தரும்."),
    (r"udyam|உத்யம்", "Udyam", "the free government registration for small businesses. The certificate shows banks that your business exists.", "சிறு தொழில்களுக்கான இலவச அரசுப் பதிவு. உங்கள் தொழில் உள்ளது என்பதற்கு வங்கியில் காட்டும் சான்று."),
    (r"mudra|முத்ரா", "MUDRA", "a government-backed loan for small businesses, given by banks without collateral. Shishu is up to ₹50,000, Kishor up to ₹5 lakh, Tarun up to ₹10 lakh.", "பிணை இல்லாமல் வங்கிகள் தரும் சிறு தொழில் கடன். சிசு ₹50,000 வரை, கிஷோர் ₹5 லட்சம் வரை, தருண் ₹10 லட்சம் வரை."),
    (r"\bemi\b|instal|தவணை", "EMI", "the equal amount you repay each month, part interest and part loan. Ask me \"EMI for 50000\" to see one.", "மாதந்தோறும் கட்டும் சமமான தொகை. அதில் வட்டியும் அசலும் உண்டு. \"50000 கடனுக்கு தவணை\" என்று கேளுங்கள்."),
    (r"\bgst\b|ஜிஎஸ்டி", "GST", "a tax on sales. Most small shops need it only after yearly sales cross the limit.", "விற்பனை மீதான வரி. ஆண்டு விற்பனை வரம்பைத் தாண்டினால்தான் பெரும்பாலான சிறு கடைகளுக்குத் தேவை."),
    (r"fssai", "FSSAI", "the food safety registration. Anyone who makes or sells food needs it, even from home.", "உணவுப் பாதுகாப்புப் பதிவு. வீட்டிலிருந்து உணவு செய்து விற்றாலும் தேவை."),
    (r"collateral|பிணை", "Collateral", "property or gold that a bank can take if a loan is not repaid. MUDRA loans are meant to be given without it.", "கடன் அடைக்காவிட்டால் வங்கி எடுக்கக்கூடிய சொத்து அல்லது நகை. முத்ரா கடனுக்கு இது தேவையில்லை."),
    (r"cibil|credit score|சிபில்", "CIBIL score", "a number from 300 to 900 that shows how well you repaid earlier loans. Higher is better.", "முந்தைய கடன்களை எப்படி அடைத்தீர்கள் என்பதைக் காட்டும் 300 முதல் 900 வரையான எண். அதிகம் நல்லது."),
    (r"depreciation|தேய்மானம்", "Depreciation", "the value a machine loses each year as it gets older.", "இயந்திரம் பழையதாகும்போது ஆண்டுதோறும் குறையும் மதிப்பு."),
    (r"invoice|\bbill\b", "Invoice", "the bill you give a customer, with the date, items and amount. Keep a copy.", "தேதி, பொருள், தொகையுடன் வாடிக்கையாளருக்குக் கொடுக்கும் பில். ஒரு நகலை வையுங்கள்."),
    (r"profit|லாபம்", "Profit", "sales minus every cost, including rent and your own wage. Sales can be high while profit is zero.", "விற்பனையிலிருந்து வாடகை, உங்கள் சம்பளம் உட்பட எல்லாச் செலவும் போக மிஞ்சுவது."),
]
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}


def is_question(t):
    return bool(QUESTION.search(t))


def arithmetic(t):
    """'40 x 60 - 900' -> 1500, only when the text is nothing but a sum."""
    s = re.sub(r"^\s*(what is|calculate|how much is)\s+|[₹,=?\s]|rs\.?", "", t.lower())
    s = re.sub(r"(?<=\d)[x×](?=[\d(])", "*", s).replace("÷", "/").replace("−", "-")
    s = re.sub(r"(\d+(?:\.\d+)?)%(?:of)(\d+(?:\.\d+)?)", r"\1*\2/100", s)
    if len(s) > 60 or not re.fullmatch(r"[\d.+\-*/()]+", s) or not re.search(r"\d[+\-*/]", s):
        return None

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError
    try:
        return ev(ast.parse(s, mode="eval").body)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return None


def custom_name(t):
    """'I want to open a pottery studio in Gugai' -> 'pottery studio'. None if no name is left."""
    s = " ".join(scrub(t).split()).lower().strip(" .!?")
    s = re.sub(r"^(yes|ok|okay|hi|hello|well|so)\b[ ,]*", "", s)
    s = re.sub(r"^(i|we)( am|'m| are|'d| would)?\b( \w+){0,3}? (to|like to) (start|open|run|do|begin|set up|sell|make|launch)\b ?", "", s)
    s = re.sub(r"^((i|we)( am| are)? |my business is |it is |it's )?(want(ing)?|run(ning)?|own(ing)?|do(ing)?|have|plan(ning)?( for)?|think(ing)?( of| about)?|start(ing)?|open(ing)?|sell(ing)?|mak(e|ing))\b (start(ing)?|open(ing)?)? ?", "", s)
    s = re.sub(r"^(a|an|the|my|our|some|new|small|own)\b (small |new |own )*", "", s)
    s = re.sub(r" (business )?(in|near|at|from) .*$", "", s)
    s = re.sub(r"\s*(தொடங்க|ஆரம்பிக்க|வைக்க|திறக்க|செய்ய|நடத்த)\S*.*$", "", s)
    s = re.sub(r"[^a-z0-9&\u0B80-\u0BFF' -]", "", s).strip(" -'")
    return s[:40].strip() if re.search(r"[a-z\u0B80-\u0BFF]{2}", s) and len(s.split()) <= 6 else None


class Answers:
    """Mixed into bot.Talk, which has self.p (plan), self.s (state), say(), L()."""

    def rs(self, n):
        from .bot import rs
        return rs(n)

    def each(self, n):
        """'about 12 glasses' in the right number."""
        return f"{n} {self.one}" if self.p.get("lang") == "ta" else self.many(n, self.one)

    @staticmethod
    def many(n, one):
        return f"{n} {one}" + ("" if str(n) == "1" else "es" if re.search(r"(s|sh|ch|x)$", one) else "s")

    @property
    def joined(self):
        return all(f in self.p for f in self.ASK)

    # ---------- which topic, and for which business
    def topic(self, k, t):
        """Answer topic k for the question t. True if something was said."""
        named = catalog.mentioned(t)
        mine = self.p.get("sector")
        other = next((b for b in named if b != mine), None) if mine not in named else None
        if k == "compare" and not (len(named) > 1 or (named and mine and named[0] != mine)):
            k = "which" if not named else "idea"
        if k in AFTER_JOINING and not self.joined:
            self.say("I can do that as soon as I know a little about your business. A few short questions first.", "உங்கள் தொழிலைப் பற்றிக் கொஞ்சம் தெரிந்ததும் அதைச் செய்கிறேன். முதலில் சில சிறிய கேள்விகள்.")
            return True
        if k in NEEDS_BUSINESS and not mine and not other:
            if k == "place" and next((a for a, w in AREAS.items() if has(t, w)), None):
                return self.area_view(t)
            self.say("That depends on the business. Tell me which one you have in mind and I'll work it out.", "அது தொழிலைப் பொறுத்தது. எந்தத் தொழில் என்று சொல்லுங்கள், கணக்கிட்டுச் சொல்கிறேன்.",
                     [("Help me choose", "தேர்வு செய்ய உதவுங்கள்", "help me choose")])
            return True
        if k in ("idea", "place", "money") and not other:
            seen = self.p.setdefault("seen", [])
            if k not in seen:
                seen.append(k)
        run = {"which": lambda: self.which(t), "home": lambda: self.which(t, home=True), "list": self.list_all, "start": self.start_plan, "earn": lambda: self.earn(t), "buy": self.buy, "risk": self.risk,
               "place": lambda: self.area_view(t) or self.place(), "register": lambda: self.register(t), "emi": lambda: self.emi(t), "compare": lambda: self.compare(named), "terms": lambda: self.terms(t),
               "report": self.report, "other": lambda: self.off_topic(t)}.get(k) or getattr(self, k if k in AFTER_JOINING | {"idea", "money"} else "", None) or (lambda: self.written(k))
        if other and k in NEEDS_BUSINESS | {"home"}:
            self.about(other, run)
        else:
            run()
        return True

    def about(self, sector, run):
        """Answer for another business without changing this founder's plan."""
        mine = self.p
        self.p = {k: v for k, v in mine.items() if k not in ("price", "unit_cost", "need", "rent")}
        self.p["sector"] = sector
        run()
        if self.out and mine.get("sector"):
            self.out[-1]["chips"] = [{"label": self.L(f"Change my plan to {self.biz}", f"என் திட்டத்தை {self.biz} ஆக மாற்று"), "send": f"change my business to {sector}"},
                                     {"label": self.L("Keep my plan", "என் திட்டமே இருக்கட்டும்"), "send": "steps"}]
        self.p = mine
        self.s["ask"] = None

    def written(self, k):
        """An answer from topics.txt, with matching stories where there are some."""
        a = understand.topics()[k]
        ids, why, en, ta = [], [], a["en"], a["ta"]
        r = STORY_REASON.get(k)
        if r:
            hit = [s for s in store.stories() if r in (s.get("reasons") or []) and s.get("lesson")]
            hit.sort(key=lambda s: (s.get("sector") != self.p.get("sector"), s.get("area") != self.p.get("area"), s["id"]))
            if hit:
                ids = [s["id"] for s in hit[:3]]
                en += f"\n\n{len(hit)} people in my stories gave this as a reason for closing. Their own words are below."
                ta += f"\n\nஎன் அனுபவங்களில் {len(hit)} பேர் கடையை மூட இதையும் காரணமாகச் சொன்னார்கள். அவர்களின் சொற்கள் கீழே."
                if any(s["origin"] == "demo" for s in hit[:3]):
                    why.append(self.L("Demo data: these stories are invented for testing.", "சோதனைத் தரவு: இந்த அனுபவங்கள் சோதனைக்காக உருவாக்கப்பட்டவை."))
        self.say(en, ta, [tuple(c) for c in a["chips"]] if self.joined else [], stories=ids, why=why)

    # ---------- choosing
    def rough_note(self):
        return self.L("Starting cost, price and cost here are rough planning figures written for this prototype, not survey data. Ask two shops before you trust them.",
                      "தொடக்கச் செலவு, விலை, செலவு இவை இந்த மாதிரிக்காக எழுதிய தோராயமான எண்கள்; கணக்கெடுப்பு அல்ல. நம்பும் முன் இரண்டு கடைகளில் கேளுங்கள்.")

    def which(self, t="", home=False):
        ns = [n[0] for n in numbers(t) if n[0] >= 1000]
        budget = ns[0] if ns else self.p.get("savings") or 50000
        rows = []
        for b in catalog.ALL.values():
            margin = b["price"] - b["unit_cost"]
            rent = 0 if home or (b["home"] and not b["rent_start"]) else b["rent_start"]
            need = (rent + advice.TAKE_HOME) / margin / advice.DAYS
            if (home and not b["home"]) or (budget and b["capital"] > budget * 1.1):
                continue
            rows.append((need / b["orders_per_day"], b, need))
        if not rows:
            rows = [(0, b, 0) for b in catalog.by_budget(0, 4)]
        rows.sort(key=lambda r: r[0])
        pick, kinds = [], set()
        for r in rows:  # one from each kind, so the choices differ
            if r[1]["kind"] not in kinds:
                kinds.add(r[1]["kind"])
                pick.append(r[1])
        pick = pick[:5]
        top = (f" up to {self.rs(budget)}", f"{self.rs(budget)} வரை ") if budget else ("", "")
        line = lambda b, l: f"• {b['en' if l == 0 else 'ta'][:1].upper() + b['en' if l == 0 else 'ta'][1:]}: " + (f"about {self.rs(b['capital'])} to start. Watch out for {b['watch'][0]}." if l == 0 else f"தொடங்க சுமார் {self.rs(b['capital'])}. கவனம்: {b['watch'][1]}.")
        where = (" that you can run from home", "வீட்டிலிருந்து செய்யக்கூடிய ") if home else ("", "")
        en = f"Here are some businesses to look at{where[0]}{top[0]}:\n" + "\n".join(line(b, 0) for b in pick)
        ta = f"{top[1]}{where[1]}நீங்கள் பார்க்கக்கூடிய தொழில்கள்:\n" + "\n".join(line(b, 1) for b in pick)
        en += "\n\nNone of these is \"best\" for everyone. Choose the one where you already know the work, or already know ten people who would pay for it."
        ta += "\n\nஎல்லோருக்கும் \"சிறந்தது\" என்று ஒன்று இல்லை. உங்களுக்கு வேலை தெரிந்த, அல்லது பணம் கொடுத்து வாங்கும் பத்துப் பேரைத் தெரிந்த தொழிலைத் தேர்ந்தெடுங்கள்."
        self.say(en, ta, [(b["en"].capitalize(), b["ta"], f"tell me about {b['id']}" if self.joined else b["id"]) for b in pick],
                 why=[self.L("I sorted them by how few sales a day would leave you a small monthly income, then took one from each kind.", "குறைந்த விற்பனையில் சிறு மாத வருமானம் தரும் வரிசையில் அடுக்கி, ஒவ்வொரு வகையிலும் ஒன்றை எடுத்தேன்."), self.rough_note()])

    def list_all(self):
        by = {}
        for b in catalog.ALL.values():
            by.setdefault(b["kind"], []).append(b)
        n = len(catalog.ALL)
        self.say(f"I have figures and stories for {n} businesses:\n" + "\n".join(f"• {KIND[k][0]}: {', '.join(b['en'] for b in v)}" for k, v in by.items()) + "\n\nYours isn't here? Type its name anyway. I can still work out your numbers, places, money and registration.",
                 f"{n} தொழில்களுக்கு எண்களும் அனுபவங்களும் உள்ளன:\n" + "\n".join(f"• {KIND[k][1]}: {', '.join(b['ta'] for b in v)}" for k, v in by.items()) + "\n\nஉங்கள் தொழில் இல்லையா? பெயரைச் சொல்லுங்கள். கணக்கு, இடம், பணம், பதிவு ஆகியவற்றுக்கு அப்போதும் உதவுவேன்.",
                 [("Help me choose", "தேர்வு செய்ய உதவுங்கள்", "help me choose")])

    def compare(self, named):
        two = list(dict.fromkeys(named))[:2]
        if len(two) == 1:
            two = [self.p["sector"], two[0]]
        en, ta, ids, mine = [], [], [], self.p
        for s in two:
            self.p = {"lang": mine.get("lang"), "area": mine.get("area"), "home": mine.get("home"), "sector": s} if s != mine.get("sector") else mine
            ev, plan, cap = advice.evidence(s), advice.unit_plan(self.p), advice.typical(s, "capital")[0]
            n = catalog.name(s)
            e = [f"about {self.rs(cap)} to start"] if cap else []
            a = [f"தொடங்க சுமார் {self.rs(cap)}"] if cap else []
            if plan:
                e.append(self.target(plan, "en"))
                a.append(self.target(plan, "ta"))
            e.append(f"stories: {ev['running']} running, {ev['closed']} closed" if ev["n"] else "no stories yet")
            a.append(f"அனுபவங்கள்: {ev['running']} நடக்கிறது, {ev['closed']} மூடியது" if ev["n"] else "இன்னும் அனுபவங்கள் இல்லை")
            w = catalog.get(s).get("watch")
            if w:
                e.append("watch out for " + w[0])
                a.append("கவனம்: " + w[1])
            en.append(n[0].capitalize() + "\n" + "\n".join("• " + x for x in e))
            ta.append(n[1] + "\n" + "\n".join("• " + x for x in a))
            ids += [x["id"] for x in ev["items"][:2]]
        self.p = mine
        self.say("\n\n".join(en) + "\n\nThe numbers can't choose for you. Test both with five paying customers each, and keep the one where people come back.",
                 "\n\n".join(ta) + "\n\nஎண்கள் மட்டும் முடிவு செய்யாது. இரண்டையும் ஐந்து பேரிடம் பணம் வாங்கிச் சோதியுங்கள். மக்கள் திரும்ப வருவதைத் தேர்ந்தெடுங்கள்.",
                 [(f"Choose {catalog.name(s)[0]}", f"{catalog.name(s)[1]} தேர்வு", f"change my business to {s}" if self.joined else s) for s in two], stories=ids, why=[self.rough_note()])

    # ---------- one business
    def target(self, plan, l):
        """Sales needed to take home the target, by day or, for rare large sales, by month."""
        one = catalog.one(self.p.get("sector"))[l == "ta"]
        if plan["earn_month"] < advice.DAYS:
            n, per = plan["earn_month"], ("a month", "மாதம்")
        else:
            n, per = plan["earn"], ("a day", "ஒரு நாளைக்கு")
        return f"about {self.many(n, one)} {per[0]} to take home {self.rs(advice.TAKE_HOME)} a month" if l == "en" else f"மாதம் {self.rs(advice.TAKE_HOME)} கையில் வர {per[1]} சுமார் {n} {one}"

    def ask_numbers(self):
        """For a business without figures: get the founder's own."""
        have = [k for k in ("price", "unit_cost") if self.p.get(k)]
        if len(have) == 1:
            left = {"price": ("the material cost of one sale, like \"my cost is 50\"", "ஒரு விற்பனைக்கான பொருள் செலவு: \"என் செலவு 50\""), "unit_cost": ("your price for one sale, like \"my price is 80\"", "ஒரு விற்பனையின் விலை: \"என் விலை 80\"")}[have[0]]
            return self.say(f"Noted. One more number: tell me {left[0]}.", f"குறித்தேன். இன்னும் ஒரு எண்: {left[1]}.")
        if len(have) == 2:
            return self.say(f"At a price of {self.rs(self.p['price'])} and a cost of {self.rs(self.p['unit_cost'])}, nothing is left from a sale. The price has to be above the cost. Try about {self.rs(self.p['unit_cost'] / 0.7)}, or find a cheaper way to make it.",
                            f"விலை {self.rs(self.p['price'])}, செலவு {self.rs(self.p['unit_cost'])} என்றால் எதுவும் மிஞ்சாது. விலை செலவை விட அதிகமாக இருக்க வேண்டும். சுமார் {self.rs(self.p['unit_cost'] / 0.7)} முயன்று பாருங்கள், அல்லது செலவைக் குறையுங்கள்.")
        self.say(f"I have no stories or figures for {self.biz} yet, so I won't guess how others did. Your own numbers are enough to work out your target. Ask two shops, then tell me:\n• \"my price is 80\" (one sale)\n• \"my cost is 50\" (material for one sale)\n• \"my rent is 4000\"",
                 f"{self.biz} தொழிலுக்கு என்னிடம் இன்னும் அனுபவங்களோ எண்களோ இல்லை. ஊகித்துச் சொல்ல மாட்டேன். உங்கள் எண்கள் போதும். இரண்டு கடைகளில் கேட்டு, என்னிடம் சொல்லுங்கள்:\n• \"என் விலை 80\" (ஒரு விற்பனை)\n• \"என் செலவு 50\" (ஒரு விற்பனைக்கான பொருள்)\n• \"என் வாடகை 4000\"",
                 [("How do I set a price?", "விலை எப்படி வைப்பது?", "how to fix my price?"), ("Arrange money", "பணம்", "money")] if self.joined else [])

    def start_plan(self):
        s = self.p["sector"]
        b, plan, m, test = catalog.get(s), advice.unit_plan(self.p), advice.money(self.p), catalog.test(s)
        regs = [r["name"] for r in advice.registrations(self.p) if r["now"]]
        en, ta = [test[0]], [test[1]]
        if b:
            en.append(f"Keep about {self.rs(m['need'])} ready. It goes on {b['buy'][0]}.")
            ta.append(f"சுமார் {self.rs(m['need'])} தயாராக வையுங்கள். இதற்காக: {b['buy'][1]}.")
        if plan:
            en.append("Know your target: " + self.target(plan, "en") + ".")
            ta.append("இலக்கு: " + self.target(plan, "ta") + ".")
        else:
            en.append("Work out your target. Tell me \"my price is 80\" and \"my cost is 50\" and I'll do it.")
            ta.append("இலக்கைக் கணக்கிடுங்கள். \"என் விலை 80\", \"என் செலவு 50\" என்று சொல்லுங்கள்.")
        en += [f"Register: {', '.join(regs)}.", "Open small, write down every sale, and look at the numbers after 30 days."]
        ta += [f"பதிவு செய்யுங்கள்: {', '.join(regs)}.", "சிறிதாகத் திறந்து, ஒவ்வொரு விற்பனையையும் எழுதுங்கள். 30 நாள் கழித்து எண்களைப் பாருங்கள்."]
        num = lambda ls: "\n".join(f"{i}. {x}" for i, x in enumerate(ls, 1))
        w = b.get("watch")
        ev = advice.evidence(s, self.p.get("area"))
        self.say(f"How to start: {self.biz}.\n{num(en)}" + (f"\n\nWatch out for {w[0]}." if w else f"\n\nI have no stories for {self.biz} yet, so I won't guess what goes wrong in it."),
                 f"{self.biz} தொடங்கும் வரிசை:\n{num(ta)}" + (f"\n\nகவனம்: {w[1]}." if w else f"\n\n{self.biz} தொழிலுக்கு இன்னும் அனுபவங்கள் இல்லை. ஊகிக்க மாட்டேன்."),
                 self.next_chips(), stories=[x["id"] for x in ev["items"][:3]], why=self.sources(plan, ev))

    def next_chips(self):
        return [("Is it a good idea?", "யோசனை சரியா?", "check my idea"), ("Where should I start?", "எங்கே தொடங்க?", "where should I start"), ("Arrange money", "பணம்", "money")] if self.joined else []

    def sources(self, plan, ev):
        why = [self.rough_note()] if catalog.get(self.p["sector"]) and (not plan or plan["rough"] or ev["few"]) else []
        return why + (self.caveat(ev) if ev["n"] else [])

    def earn(self, t):
        plan = advice.unit_plan(self.p)
        if not plan:
            return self.ask_numbers()
        q, ev = plan["typical"], advice.evidence(self.p["sector"], self.p.get("area"))
        ns = [n[0] for n in numbers(t) if n[0] >= 2000]
        goal = ns[0] if ns else 0
        en = f"One sale leaves you about {self.rs(plan['margin'])} (price {self.rs(plan['price'])}, cost {self.rs(plan['cost'])})."
        ta = f"ஒரு விற்பனையில் சுமார் {self.rs(plan['margin'])} மிஞ்சும் (விலை {self.rs(plan['price'])}, செலவு {self.rs(plan['cost'])})."
        if q:
            n, per = (f"{q:g}", ("a day", "ஒரு நாளைக்கு")) if q >= 1 else (f"{q * advice.DAYS:.0f}", ("a month", "மாதம்"))
            month = float(n) * plan["margin"] * (advice.DAYS if q >= 1 else 1) - plan["rent"]
            half = (month + plan["rent"]) / 2 - plan["rent"]
            en += f"\n\nIf you sell {self.each(n)} {per[0]}" + (f" for {advice.DAYS} days" if q >= 1 else "") + f" and pay {self.rs(plan['rent'])} rent, about {self.rs(month)} is left in a month. Half the sales would " + (f"leave about {self.rs(half)}." if half > 0 else f"mean a loss of about {self.rs(-half)}.")
            ta += f"\n\n{per[1]} {self.each(n)} விற்று, {self.rs(plan['rent'])} வாடகை கொடுத்தால், மாதம் சுமார் {self.rs(month)} மிஞ்சும். விற்பனை பாதியானால் " + (f"சுமார் {self.rs(half)}." if half > 0 else f"சுமார் {self.rs(-half)} நஷ்டம்.")
        if goal:
            need = -(-(goal + plan["rent"]) // plan["margin"])
            day = -(-need // advice.DAYS)
            en += f"\n\nTo take home {self.rs(goal)} a month you need about {self.each(f'{need:.0f}')} a month, or {day:.0f} each working day."
            ta += f"\n\nமாதம் {self.rs(goal)} கையில் வர, மாதம் சுமார் {self.each(f'{need:.0f}')} தேவை. அதாவது ஒரு வேலை நாளுக்கு {day:.0f}."
        else:
            en += "\n\nYou need " + self.target(plan, "en") + "."
            ta += "\n\n" + self.target(plan, "ta") + " தேவை."
        en += " Power, helpers and loan repayments come out of this too. Nobody can promise an income, so start with the low figure."
        ta += " மின்சாரம், உதவியாளர், கடன் தவணை இதிலிருந்தே போகும். வருமானத்தை யாரும் உறுதி சொல்ல முடியாது. குறைந்த எண்ணையே நம்புங்கள்."
        self.say(en, ta, self.next_chips(), stories=[s["id"] for s in ev["items"] if s.get("outcome") == "running"][:3], why=self.sources(plan, ev))

    def buy(self):
        b = catalog.get(self.p["sector"])
        if not b:
            return self.say(f"I don't have a checked list for {self.biz}. To make your own, spend one full day in a running shop and write down everything they touch. Then mark each item: must have on day one, can rent, or can wait. Get three prices for each must-have.",
                            f"{self.biz} தொழிலுக்குச் சரிபார்த்த பட்டியல் என்னிடம் இல்லை. நடக்கும் ஒரு கடையில் ஒரு நாள் இருந்து, பயன்படுத்தும் எல்லாவற்றையும் எழுதுங்கள். பிறகு முதல் நாளே தேவை, வாடகைக்கு எடுக்கலாம், பிறகு வாங்கலாம் என்று பிரியுங்கள்.")
        need, ids = advice.typical(b["id"], "capital")
        self.say(f"For {self.biz} you usually need {b['buy'][0]}.\n\nTogether with first stock and advance, plan for about {self.rs(need)}. Buy second-hand or rent for the first three months where you can, and keep one month of expenses aside.",
                 f"{self.biz} தொழிலுக்குப் பொதுவாகத் தேவை: {b['buy'][1]}.\n\nமுதல் சரக்கும் முன்பணமும் சேர்த்து சுமார் {self.rs(need)} திட்டமிடுங்கள். முடிந்தால் முதல் மூன்று மாதம் பழைய பொருளோ வாடகையோ பயன்படுத்துங்கள். ஒரு மாதச் செலவைத் தனியாக வையுங்கள்.",
                 self.next_chips(), stories=ids[:3], why=[self.rough_note()])

    def risk(self):
        s = self.p["sector"]
        ev, w = advice.evidence(s, self.p.get("area")), catalog.get(s).get("watch")
        closed = [x for x in ev["items"] if x.get("outcome") == "closed"]
        if not ev["n"]:
            every = advice.Counter(r for x in store.stories() for r in (x.get("reasons") or [])).most_common(4)
            return self.say(f"I have no {self.biz} stories yet, so I won't guess what goes wrong in it. Across the other businesses in my stories, people closed most often because of: " + ", ".join(f"{r} ({n})" for r, n in every) + ".",
                            f"{self.biz} அனுபவங்கள் இன்னும் இல்லை. ஊகிக்க மாட்டேன். மற்ற தொழில்களில் மூடியதற்கு அதிகம் சொன்ன காரணங்கள்: " + ", ".join(f"{self.reason(r)} ({n})" for r, n in every) + ".", self.next_chips())
        en, ta = [], []
        if w:
            en.append(f"In {self.biz}, watch out for {w[0]}.")
            ta.append(f"{self.biz} தொழிலில் கவனம்: {w[1]}.")
        if ev["reasons"]:
            en.append("Why people in my stories closed: " + ", ".join(f"{r} ({n})" for r, n in ev["reasons"][:4]) + ".")
            ta.append("என் அனுபவங்களில் மூடிய காரணங்கள்: " + ", ".join(f"{self.reason(r)} ({n})" for r, n in ev["reasons"][:4]) + ".")
        en.append("Protect yourself: test before you rent, sell without credit, and keep one month of expenses aside.")
        ta.append("பாதுகாப்பு: வாடகைக்கு முன் சோதியுங்கள், கடனுக்கு விற்காதீர்கள், ஒரு மாதச் செலவைத் தனியாக வையுங்கள்.")
        self.say("\n\n".join(en), "\n\n".join(ta), self.next_chips(), stories=[x["id"] for x in closed[:4]], why=self.caveat(ev))

    def area_view(self, t):
        """'Is Gugai good for a bakery?' -> how that one area compares. False if no area is named."""
        area = next((a for a, w in AREAS.items() if has(t, w)), None)
        rows = advice.places(self.p.get("sector"))["rows"]
        i = next((i for i, r in enumerate(rows) if r["name"] == area), None)
        if i is None:
            return False
        r, best = rows[i], rows[0]
        biz = (self.biz, self.biz) if self.p.get("sector") else ("a small shop", "சிறு கடை")
        rent = (f"Rent in my stories is about {self.rs(r['rent'])}.", f"என் அனுபவங்களில் வாடகை சுமார் {self.rs(r['rent'])}.") if r["rent"] else ("I don't know the usual rent there.", "அங்கே வாடகை எவ்வளவு என்று தெரியவில்லை.")
        c = r["counts"]
        near = [(n, c.get(k, 0)) for k, n in (("schools", ("schools", "பள்ளிகள்")), ("colleges", ("colleges", "கல்லூரிகள்")), ("hospitals", ("hospitals", "மருத்துவமனைகள்")), ("offices", ("offices", "அலுவலகங்கள்")), ("markets", ("markets", "சந்தைகள்"))) if c.get(k)]
        en = f"{area} is number {i + 1} of {len(rows)} Salem areas for {biz[0]}, with a score of {r['score']} out of 100.\n• {rent[0]}\n• On the map nearby: " + (", ".join(f"{v} {n[0]}" for n, v in near) or "very little is marked") + "."
        ta = f"{biz[1]} தொழிலுக்கு, சேலத்தின் {len(rows)} பகுதிகளில் {self.at(area)} {i + 1}-வது இடம். மதிப்பெண் 100-க்கு {r['score']}.\n• {rent[1]}\n• அருகில் வரைபடத்தில்: " + (", ".join(f"{n[1]} {v}" for n, v in near) or "அதிகம் குறிக்கப்படவில்லை") + "."
        if self.p.get("sector"):
            en += f"\n• My stories there: {r['running']} running, {r['closed']} closed."
            ta += f"\n• அங்கே என் அனுபவங்கள்: {r['running']} நடக்கிறது, {r['closed']} மூடியது."
        if i:
            en += f"\n\n{best['name']} scores highest, at {best['score']}. Stand in both at your busiest hour before you decide."
            ta += f"\n\nஅதிக மதிப்பெண் {self.at(best['name'])}: {best['score']}. முடிவு செய்யும் முன், கூட்ட நேரத்தில் இரண்டு இடத்திலும் நின்று பாருங்கள்."
        self.say(en, ta, [(f"Choose {area}", f"{self.at(area)} தேர்வு", f"my area is {area}"), ("Compare all areas", "எல்லாப் பகுதிகளும்", "where should I start")] if self.joined else [], stories=r["ids"][:3],
                 why=[self.L("Score: customers nearby 35%, past stories 25%, few rivals 20%, low rent 20%. Rent and past results come from invented demo stories for now.",
                             "மதிப்பெண்: அருகில் வாடிக்கையாளர் 35%, முந்தைய அனுபவம் 25%, குறைந்த போட்டி 20%, குறைந்த வாடகை 20%. வாடகையும் முந்தைய நிலையும் இப்போது சோதனைத் தரவு.")])
        return True

    # ---------- money questions with a number
    def emi(self, t):
        ns = [n[0] for n in numbers(t) if n[0] >= 1000]
        m = advice.money(self.p) if self.p.get("sector") and not ns else None
        amount = ns[0] if ns else (m or {}).get("gap") or 50000
        r = advice.LOAN_RATE / 12
        rows = [(n, -(-amount * r // (1 - (1 + r) ** -n))) for n in (12, 24, 36, 60)]
        rate = f"{advice.LOAN_RATE:.0%}"
        self.say(f"For a loan of {self.rs(amount)} at an assumed {rate} a year:\n" + "\n".join(f"• {n} months: about {self.rs(e)} a month, {self.rs(e * n - amount)} interest in all" for n, e in rows) + "\n\nA longer loan is easier each month but costs more in total. Keep the instalment under 40% of what your shop leaves you. Your bank decides the real rate.",
                 f"{self.rs(amount)} கடனுக்கு, ஆண்டுக்கு {rate} வட்டி என்று கொண்டால்:\n" + "\n".join(f"• {n} மாதம்: மாதம் சுமார் {self.rs(e)}, மொத்த வட்டி {self.rs(e * n - amount)}" for n, e in rows) + "\n\nகாலம் கூடினால் மாதத் தவணை குறையும், மொத்த வட்டி கூடும். கடையில் மிஞ்சும் பணத்தில் 40%-க்குள் தவணை இருக்கட்டும். உண்மையான வட்டியை வங்கி முடிவு செய்யும்.",
                 [("Which loans suit me?", "எனக்கு எந்தக் கடன்?", "money")] if self.joined else [])

    def terms(self, t):
        hit = [x for x in TERMS if re.search(x[0], t, re.I)][:2]
        if not hit:
            return self.unsure(t)
        self.say("\n\n".join(f"{n}: {en}" for _, n, en, _ in hit), "\n\n".join(f"{n}: {ta}" for _, n, _, ta in hit))

    def report(self):
        self.say("Your project report is ready to open. It has your cost, funds, expected month and risks, taken from your plan. It is a draft: put in your own quotes before you give it to a bank.",
                 "உங்கள் திட்ட அறிக்கை தயார். செலவு, பணம், எதிர்பார்க்கும் மாதம், ஆபத்துகள் உங்கள் திட்டத்திலிருந்து வருகின்றன. இது வரைவு: வங்கிக்குக் கொடுக்கும் முன் உங்கள் உண்மையான விலைகளை எழுதுங்கள்.",
                 [("Practise the bank interview", "வங்கி நேர்காணல் பயிற்சி", "bank interview")], links=[{"label": self.L("Open my project report", "என் திட்ட அறிக்கை"), "url": "/report"}])

    # ---------- when it is not clear, or not about business
    def help_chips(self):
        return [("Help me choose a business", "தொழிலைத் தேர்வு செய்ய", "help me choose")] + ([("Find a place", "இடம் தேட", "where should I start"), ("Arrange money", "பணம்", "money"), ("Get customers", "வாடிக்கையாளர்கள்", "how to get customers")] if self.joined else [])

    def last_ai(self):
        """The previous answer, if the AI wrote it."""
        bots = [m for m in store.history(self.fid)[-6:] if m["who"] == "bot" and not m.get("ticket")]
        return next((m["text"] for m in bots[::-1] if m.get("ai")), "") if any(m.get("ai") for m in bots[-2:]) else ""

    def from_ai(self, t, notes=True):
        """Let an AI write the answer: Claude if it is switched on, else the free model on this computer. False if neither can."""
        lang = "ta" if re.search(r"[\u0B80-\u0BFF]", t) else self.p.get("lang", "en")
        facts = {k: self.p[k] for k in ("sector", "area", "home", "savings", "price", "unit_cost", "rent") if self.p.get(k) is not None}
        a = claude_layer.answer(scrub(t), facts, lang) if claude_layer.enabled() else None
        if a:
            self.say(a, a, why=[self.L("General advice written by Claude, an AI. It does not come from the stories. Check it before you act.", "Claude என்ற AI எழுதிய பொது ஆலோசனை. அனுபவங்களிலிருந்து வந்தது அல்ல. செயல்படும் முன் சரிபாருங்கள்.")])
            return True
        if not local_ai.ready() or local_ai.busy():
            return False
        about = re.search(r"\b(my|our|shop|business|customers?|sell|sales|plan|tiffin|loan|money)\b|என்|கடை|தொழில்|வாடிக்கை|பண|விற்", t.lower())
        plan = "" if not about else ", ".join(f"{k.replace('_', ' ')}: {catalog.name(v)[0] if k == 'sector' else v}" for k, v in facts.items())
        known = [understand.topics()[k][lang] for k, sure in understand.guess(t)[:2] if sure >= 0.12 and k not in ("other", "hello", "thanks")] if notes and len(t.split()) > 3 else []
        before = [(m["who"], m["text"][:300]) for m in store.history(self.fid)[-6:] if m.get("text") and not m.get("ticket")]
        q, last = scrub(t)[:600], self.last_ai() if FOLLOW.search(t) else ""
        if last:
            q += f"\n(This is about your last answer. Add new details to it, do not repeat it. Your last answer was: {last[:500]})"
        ask = local_ai.prompt(q, lang, plan, "\n---\n".join(x[:700] for x in known if x), before)
        source = "\n".join(m["content"] for m in ask)
        self.say("", "", ai=True, _ask=(ask, None if re.search(r"\d", t) else lambda text: local_ai.grounded(text, source, only_money=True)))
        return True

    def explain(self):
        """The app's last piece of advice in simple words, built only from that advice and the owners' stories."""
        last = next((m for m in store.history(self.fid)[::-1] if m["who"] == "bot" and not m.get("ai") and len(m.get("text", "")) > 120), None)
        if not last or not local_ai.ready() or local_ai.busy():
            return self.say("I can't explain it just now. Please try again in a minute.", "இப்போது விளக்க முடியவில்லை. ஒரு நிமிடம் கழித்து முயற்சி செய்யுங்கள்.")
        about = [x for x in store.stories() if x["id"] in (last.get("stories") or [])][:3]
        self.say("", "", ai=True, stories=[x["id"] for x in about], _ask=local_ai.explain(last["text"], [x["text"] for x in about], self.p.get("lang", "en")))

    def off_topic(self, t):
        if self.from_ai(t, notes=False):
            return
        self.say("I only know about starting and running a small business, so I can't help with that one. Ask me anything about your shop: choosing it, prices, customers, loans, licences, or a problem you have today.",
                 "சிறு தொழில் தொடங்குவது, நடத்துவது பற்றி மட்டுமே எனக்குத் தெரியும். அதற்கு உதவ முடியவில்லை. உங்கள் கடை பற்றி எதையும் கேளுங்கள்: தொழில் தேர்வு, விலை, வாடிக்கையாளர், கடன், உரிமம், இன்றைய பிரச்சனை.", self.help_chips())

    def refuse(self):
        self.say("I can't help with that one. It is against the law, or only the government can run it, and it could bring a fine, a police case or worse. I'm glad to help you find a safe business for the same money.",
                 "அதற்கு உதவ முடியாது. அது சட்டத்துக்கு எதிரானது, அல்லது அரசு மட்டுமே நடத்தக்கூடியது. அபராதமோ காவல்துறை வழக்கோ வரலாம். அதே பணத்தில் பாதுகாப்பான தொழிலைக் கண்டுபிடிக்க உதவுகிறேன்.",
                 [("Help me choose", "தேர்வு செய்ய உதவுங்கள்", "help me choose")])

    def unsure(self, t):
        """Not certain: say so, and offer the closest questions as buttons."""
        if self.from_ai(t):
            return
        self.offered = True
        self.say("I want to be sure I answer the right question. Did you mean one of these? You can also ask it in other words, in Tamil or English.",
                 "சரியான கேள்விக்குப் பதில் சொல்ல விரும்புகிறேன். இவற்றில் ஒன்றைக் கேட்கிறீர்களா? வேறு சொற்களிலும் கேட்கலாம்.", (self.closest(t) + self.help_chips())[:4])

    def closest(self, t, skip=()):
        """The nearest topics as ready-made questions."""
        chips, tops = [], [k for k, _ in understand.guess(t) if k not in {"other", "hello", "thanks", "terms", "close", *skip}]
        fill = lambda q, l: re.sub(r"\s+", " ", q.replace("AREA", self.L("Fairlands", "ஃபேர்லேண்ட்ஸ்")).replace("NUM", "50000").replace("BIZ", catalog.name(self.p.get("sector"))[l] if self.p.get("sector") else ("a tea stall", "டீ கடை")[l]))
        for k in tops[:3]:
            qs = understand.topics()[k]["ask"]
            ta = next((q for q in qs if re.search(r"[\u0B80-\u0BFF]", q)), qs[0])
            en = fill(qs[0], 0)
            chips.append((en[:1].upper() + en[1:], fill(ta, 1), self.L(en, fill(ta, 1))))
        return chips
