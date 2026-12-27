// How much must I sell a day? Same formula the server uses in its advice.
import { useEffect, useState } from "react";
import { BIZ, DAYS, money, perDay, TAKE_HOME, tally, useApp, word } from "../core.jsx";
import { Count, Tip } from "./bits.jsx";

export function Calculator({ stories, sector }) {
  const { t } = useApp(), s = tally(stories.filter(x => x.sector === sector)), b = BIZ[sector], known = !!(s.price && s.cost);
  const start = () => ({ price: known ? s.price : b?.price || 300, cost: known ? s.cost : b?.unit_cost || 150, rent: s.rent ?? b?.rent_start ?? 5000, home: TAKE_HOME });
  const [v, setV] = useState(start);
  useEffect(() => setV(start()), [sector, stories.length]);
  const set = k => e => setV({ ...v, [k]: Math.max(0, Math.min(1e6, +e.target.value.replace(/[^\d.]/g, ""))) });
  const each = v.price - v.cost, earn = perDay(v.price, v.cost, v.rent, v.home), one = t(...(b?.one || ["sale", "விற்பனை"])), usual = s.orders || b?.orders_per_day,
    low = each > 0 && (v.rent + v.home) / each < DAYS, big = n => (low ? Math.ceil(n / each) : Math.ceil(n / each / DAYS)); // few, large sales are counted by the month
  // Called as a function, not a component, so typing keeps its focus.
  const field = (k, label, max, step, tip) => <div className="calcRow" key={k}><label htmlFor={"c-" + k}>{label}{tip && <Tip text={tip} />}</label><span className="rupee"><input id={"c-" + k} inputMode="numeric" value={v[k]} onChange={set(k)} /></span><input type="range" min="0" max={max} step={step} value={Math.min(max, v[k])} onChange={set(k)} aria-label={label} style={{ "--p": (100 * Math.min(max, v[k])) / max + "%" }} /></div>;
  const base = b?.price || 300, unit = 10 ** Math.floor(Math.log10(base * 4)), top = Math.max(20, Math.ceil((base * 4) / unit) * unit), step = base < 20 ? 0.5 : base < 1000 ? 5 : 100;
  return <div className="calc"><div className="calcIn">
    {field("price", t(`Price of one ${one}`, `ஒரு ${one} விலை`), top, step)}
    {field("cost", t("What that one sale costs you", "அந்த விற்பனைக்கு ஆகும் செலவு"), top, step, t("Materials used for that one sale: rice, gas, thread, parts.", "அந்த ஒரு விற்பனைக்கான பொருட்கள்: அரிசி, கேஸ், நூல், உதிரி."))}
    {field("rent", t("Rent and fixed costs a month", "மாத வாடகை, நிலையான செலவு"), 30000, 500, t("Money you pay even on a day with no sales.", "விற்பனை இல்லாத நாளிலும் கட்ட வேண்டிய பணம்."))}
    {field("home", t("What you want to take home a month", "மாதம் கையில் வேண்டியது"), 50000, 1000)}
    <p className="hint">{known ? t(`Starts with middle figures from ${s.n} sample ${word(sector, t).toLowerCase()} stories. Type your own.`, `${s.n} மாதிரி அனுபவங்களின் நடு மதிப்புடன் தொடங்குகிறது. உங்களுடையதை எழுதுங்கள்.`) : b ? t("Starts with rough figures written for this prototype. They are not survey data, so type your own.", "இந்த மாதிரிக்காக எழுதிய தோராயமான எண்களுடன் தொடங்குகிறது. கணக்கெடுப்பு அல்ல. உங்களுடையதை எழுதுங்கள்.") : t("Our stories don't give a price for this business, so these are only starting numbers. Type your own.", "இந்தத் தொழிலுக்கு விலை விவரம் அனுபவங்களில் இல்லை. உங்கள் எண்களை எழுதுங்கள்.")}</p></div>
    <div className="bill" aria-live="polite"><h3>{t("Your day, worked out", "உங்கள் ஒரு நாள் கணக்கு")}</h3>
      <dl><div><dt>{t(`Left from each ${one}`, `ஒரு ${one} மீதி`)}</dt><dd>{money(each)}</dd></div><div><dt>{t("Rent and fixed costs", "வாடகை, நிலையான செலவு")}</dt><dd>{money(v.rent)}</dd></div><div><dt>{t("Working days a month", "மாத வேலை நாட்கள்")}</dt><dd>{DAYS}</dd></div></dl>
      {each <= 0 ? <p className="billBad">{t("You lose money on every sale. Raise the price or lower the cost.", "ஒவ்வொரு விற்பனையிலும் நஷ்டம். விலையை உயர்த்துங்கள் அல்லது செலவைக் குறையுங்கள்.")}</p>
        : <><div className="billBig"><b><Count to={big(v.rent)} /></b><span>{low ? t("a month only to survive", "மாதத்துக்கு, கடை தாங்க மட்டும்") : t("a day only to survive", "ஒரு நாளைக்கு, கடை தாங்க மட்டும்")}<Tip text={t("Break-even: sales cover rent and materials, and nothing is left for you.", "சமநிலை: வாடகையும் பொருளும் ஈடாகும், உங்களுக்கு மீதி இல்லை.")} /></span></div>
          <div className="billBig earn"><b><Count to={big(v.rent + v.home)} /></b><span>{low ? t(`a month to take home ${money(v.home)}`, `மாதத்துக்கு, ${money(v.home)} கையில் வர`) : t(`a day to take home ${money(v.home)}`, `ஒரு நாளைக்கு, ${money(v.home)} கையில் வர`)}</span></div>
          {usual && usual >= 1 && <p>{s.orders ? t(`Owners in these stories usually sold about ${Math.round(usual)} a day.`, `இந்த அனுபவங்களில் வழக்கமாக ஒரு நாளைக்கு சுமார் ${Math.round(usual)}.`) : t(`A rough guess for a usual shop is ${Math.round(usual)} a day.`, `வழக்கமான கடைக்குத் தோராயமாக ஒரு நாளைக்கு ${Math.round(usual)}.`)} {earn > usual ? t("Your target is higher than that, so be careful.", "உங்கள் இலக்கு அதைவிட அதிகம். கவனம்.") : ""}</p>}</>}
      <p className="billFoot">{t("An estimate, not a promise.", "இது மதிப்பீடு, உறுதி அல்ல.")}</p></div></div>;
}
