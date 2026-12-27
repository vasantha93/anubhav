import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "motion/react";
import { ArrowLeft, ArrowRight, Check, HeartHandshake, Sparkles } from "lucide-react";
import { api, CASH, fieldName, show, town, useApp, useMic, useStories, useTitle, word } from "../core.jsx";
import { BizPick, Failed, Loading, PageHead } from "../components/bits.jsx";
import { MicButton } from "../components/Chat.jsx";
import { Marked } from "../components/Story.jsx";

const SAMPLE = "நான் குகை பகுதியில் டிபன் கடை வைத்தேன். 30,000 ரூபாய் சேமிப்பில் ஆரம்பித்தேன். வாடகை 40,000 ரூபாய். தினமும் 45 சாப்பாடு விற்றேன். உணவு நிறைய வீணானது. 9 மாதத்தில் கடையை மூடிவிட்டேன். என் அறிவுரை: ஆர்டர் உள்ள அளவுக்கு மட்டும் சமையுங்கள்.";
const NUM = [...CASH, "orders_per_day", "months"], clean = v => String(v ?? "").replace(/[₹,\s]/g, "");
const EMPTY = { main: "", good: "", bad: "" };

export function Share() {
  const { t, err } = useApp(), { d, failed, load } = useStories();
  const [step, setStep] = useState(0), [w, setW] = useState(EMPTY), [r, setR] = useState(null), [f, setF] = useState({}), [mine, setMine] = useState({}), [bad, setBad] = useState({}), [ok, setOk] = useState(false), [mentor, setMentor] = useState(false), [ask, setAsk] = useState(null), [msg, setMsg] = useState(""), [busy, setBusy] = useState(false), [sent, setSent] = useState(false), [otherBiz, setOtherBiz] = useState(false), [ai, setAi] = useState(null), touched = useRef({}), turn = useRef(0);
  const [live, mic] = useMic(x => setW(v => ({ ...v, main: (v.main + " " + x + ".").trim() })), true);
  useTitle(t("Share experience", "அனுபவம் பகிர்"));
  if (failed) return <Failed retry={load} />;
  if (!d) return <Loading />;
  const names = [t("Your words", "உங்கள் வார்த்தைகள்"), t("The shop", "கடை"), t("The money", "பணம்"), t("The lesson", "பாடம்"), t("Check and send", "சரிபார்த்து அனுப்பு")];
  const text = [w.main.trim(), w.good.trim(), w.bad.trim()].filter(Boolean).join("\n");
  const move = n => { setMsg(""); setAsk(null); setStep(n); document.querySelector(".shareForm")?.scrollIntoView({ behavior: "smooth", block: "start" }); };
  const set = (k, v) => { setF(x => ({ ...x, [k]: v })); setMine(x => ({ ...x, [k]: true })); touched.current[k] = true; setBad(x => ({ ...x, [k]: null })); setAsk(null); };
  const doubt = k => r?.doubts.find(x => x.field === k && x.value != null && clean(x.value) === clean(f[k]));
  const said = k => { const v = r?.record[k]; return v && !Array.isArray(v.value) && clean(v.value) === clean(f[k]) ? v.evidence : null; };
  // The rules answer at once. The AI then reads the same words and fills what is still blank, never what was typed.
  const dig = async words => {
    const n = ++turn.current; setAi("reading");
    const x = await api("/api/extract/more", { text: words }).catch(() => null);
    if (n !== turn.current) return;
    if (x?.by !== "ai") return setAi(null);
    setR(o => ({ ...o, record: x.record, doubts: x.doubts }));
    setF(o => { const y = { ...o }; Object.entries(x.record).forEach(([k, v]) => { if (!touched.current[k] && !String(y[k] ?? "").trim()) y[k] = v.value; }); return y; });
    setAi(Object.values(x.record).filter(v => v.by === "ai").length);
  };
  const read = async () => {
    if (text.length < 20) return setBad({ main: t("Please tell a little more, at least one full sentence.", "இன்னும் கொஞ்சம் சொல்லுங்கள், குறைந்தது ஒரு முழு வாக்கியம்.") });
    if (r?.said === text) return move(1);
    setBusy(true); setMsg("");
    try { const x = await api("/api/extract", { text }); setR({ ...x, said: text }); setF(o => Object.fromEntries(d.fields.map(k => [k, mine[k] ? o[k] : x.record[k]?.value ?? (k === "reasons" ? [] : "")]))); move(1); if (x.more) dig(text); } catch (e) { setMsg(err(e)); }
    setBusy(false);
  };
  const next = () => {
    const b = {}, must = t("Please choose one.", "ஒன்றைத் தேர்வு செய்யுங்கள்.");
    if (step === 1) { if (!f.sector) b.sector = must; if (!f.outcome) b.outcome = must; }
    (step === 1 ? ["months"] : step === 2 ? [...CASH, "orders_per_day"] : []).forEach(k => { const v = clean(f[k]); if (v && !(+v > 0 && +v < 1e8)) b[k] = t("Write a number, like 5000.", "எண்ணாக எழுதுங்கள். உதாரணம்: 5000."); });
    setBad(b);
    if (Object.keys(b).length) return document.getElementById("s-" + Object.keys(b)[0])?.focus();
    move(step + 1);
  };
  const send = async sure => {
    const record = {};
    d.fields.forEach(k => { const v = f[k]; if (k === "reasons") { if (v?.length) record[k] = v; } else if (String(v ?? "").trim()) record[k] = NUM.includes(k) ? clean(v) : String(v).trim(); });
    setBusy(true); setMsg("");
    try { await api("/api/stories", { text: r.text, record, consent: ok, mentor, sure }); setSent(true); } catch (e) { if (e.doubts) setAsk(e.doubts); else setMsg(err(e)); }
    setBusy(false);
  };
  const restart = () => { setStep(0); setW(EMPTY); setR(null); setF({}); setMine({}); setAi(null); touched.current = {}; turn.current += 1; setOk(false); setMentor(false); setOtherBiz(false); setSent(false); };
  if (sent) return <section className="thanks"><motion.span className="tick" initial={{ scale: 0.4, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ type: "spring", stiffness: 260, damping: 16 }}><Check aria-hidden="true" /></motion.span><h1>{t("Thank you. Your story is with our team.", "நன்றி. உங்கள் அனுபவம் எங்கள் குழுவிடம் உள்ளது.")}</h1><p>{t("They read it before anyone else can see it. Your name is not attached.", "மற்றவர்கள் பார்க்கும் முன் எங்கள் குழு படிக்கும். உங்கள் பெயர் இருக்காது.")}</p><div className="cta"><button type="button" className="btn line" onClick={restart}>{t("Share another", "இன்னொன்று பகிர")}</button><Link className="btn primary" to="/app/stories">{t("Read other stories", "மற்ற அனுபவங்களைப் படி")}</Link></div></section>;

  const note = k => { const q = doubt(k), s = said(k); return bad[k] ? <small id={"s-" + k + "h"} className="err">{bad[k]}</small> : q ? <small id={"s-" + k + "h"} className="odd">{t(`${show(k, q.value, t)} is unusual. Did you mean that?`, `${show(k, q.value, t)} வழக்கத்துக்கு மாறானது. சரியா?`)}{q.suggest && <button type="button" onClick={() => set(k, q.suggest)}>{t("Change to ", "மாற்று: ")}{show(k, q.suggest, t)}</button>}</small> : s ? <small id={"s-" + k + "h"}>{t("You said: ", "நீங்கள் சொன்னது: ")}“{s}”</small> : null; };
  const input = (k, label, hint) => <div className={"field" + (bad[k] ? " bad" : doubt(k) ? " doubt" : "")} key={k}><label htmlFor={"s-" + k}>{label || fieldName(k, t)}</label>{hint && <p className="hint">{hint}</p>}<span className={CASH.includes(k) ? "rupee" : ""}><input id={"s-" + k} inputMode={NUM.includes(k) ? "numeric" : undefined} value={f[k] ?? ""} onChange={e => set(k, e.target.value)} aria-invalid={!!bad[k]} aria-describedby={"s-" + k + "h"} /></span>{note(k)}</div>;
  const choose = (k, label, opts) => <fieldset className={"field" + (bad[k] ? " bad" : "")} key={k}><legend>{label}</legend><div className="picks">{opts.map(([v, l], i) => <button type="button" id={i ? undefined : "s-" + k} key={v} aria-pressed={f[k] === v} onClick={() => set(k, v)}>{l}</button>)}</div>{note(k)}</fieldset>;
  const area = (k, label, hint, rows) => <div className={"field" + (bad[k] ? " bad" : "")}><label htmlFor={"w-" + k}>{label}</label><p className="hint" id={"w-" + k + "h"}>{hint}</p><textarea id={"w-" + k} rows={rows} maxLength={k === "main" ? 3500 : 700} value={w[k]} onChange={e => { setW({ ...w, [k]: e.target.value }); setBad({}); }} aria-describedby={"w-" + k + "h"} />{bad[k] && <small className="err">{bad[k]}</small>}</div>;
  const pages = [
    () => <><h2>{t("Tell it the way you'd tell a friend", "நண்பரிடம் சொல்வது போல் சொல்லுங்கள்")}</h2>
      {area("main", t("What happened?", "என்ன நடந்தது?"), t("Where the shop was, how much you started with, the rent, how it went, and why it closed if it did.", "கடை எங்கே, எவ்வளவு பணம், வாடகை, எப்படி நடந்தது, மூடியிருந்தால் ஏன்."), 6)}
      <div className="cta"><MicButton live={live} onClick={mic}><span>{live ? t("I'm listening… tap to stop", "கேட்கிறேன்… நிறுத்தத் தொடுங்கள்") : t("Speak instead", "பேசிச் சொல்லுங்கள்")}</span></MicButton><button type="button" className="textBtn" onClick={() => setW({ ...EMPTY, main: SAMPLE })}>{t("Fill in a sample", "மாதிரியைப் பார்")}</button></div>
      <div className="two">{area("good", t("What worked well?", "எது நன்றாக வேலை செய்தது?"), t("Optional", "விரும்பினால்"), 3)}{area("bad", t("What didn't work?", "எது வேலை செய்யவில்லை?"), t("Optional", "விரும்பினால்"), 3)}</div></>,
    () => <><h2>{t("About the shop", "கடையைப் பற்றி")}</h2><p className="hint">{t("We filled in what we found in your words. Change anything that's wrong.", "உங்கள் வார்த்தைகளிலிருந்து நிரப்பினோம். தவறானதை மாற்றுங்கள்.")}</p>
      <div className={"field" + (bad.sector ? " bad" : "")}><label htmlFor="s-sector">{t("Business type", "தொழில் வகை")}</label><BizPick id="s-sector" value={otherBiz ? "other" : f.sector || ""} onChange={x => { setOtherBiz(x === "other"); set("sector", x === "other" ? "" : x); }} all={t("Choose one", "ஒன்றைத் தேர்வு செய்யுங்கள்")} other={t("Something else", "வேறு தொழில்")} />{otherBiz && <input value={f.sector || ""} maxLength={40} onChange={e => set("sector", e.target.value)} aria-label={t("Name of the business", "தொழிலின் பெயர்")} placeholder={t("Name of the business", "தொழிலின் பெயர்")} />}{note("sector")}</div>{choose("outcome", t("How is it now?", "இப்போது எப்படி?"), [["running", t("Still running", "இன்னும் நடக்கிறது")], ["closed", t("Closed", "மூடியது")]])}
      <div className="two"><div className="field"><label htmlFor="s-area">{t("Area in Salem", "சேலத்தில் பகுதி")}</label><select id="s-area" value={f.area || ""} onChange={e => set("area", e.target.value)}><option value="">{t("Not said", "சொல்லவில்லை")}</option>{[...new Set([...d.areas, f.area].filter(Boolean))].map(x => <option key={x} value={x}>{town(x, t)}</option>)}</select>{note("area")}</div>{input("months", t("How many months did it run?", "எத்தனை மாதம் நடந்தது?"))}</div></>,
    () => <><h2>{t("The money", "பணம்")}</h2><p className="hint">{t("Leave blank whatever you don't remember. We never change a figure without asking you.", "நினைவில்லாததை விட்டுவிடுங்கள். கேட்காமல் எண்ணை மாற்ற மாட்டோம்.")}</p><div className="two">{input("capital", t("Money you started with", "தொடங்கிய பணம்"))}{input("funding", t("Where that money came from", "பணம் எங்கிருந்து வந்தது"))}{input("rent_start", t("Monthly rent at the start", "தொடக்கத்தில் மாத வாடகை"))}{input("rent_end", t("Monthly rent later, if it changed", "பிறகு மாறிய வாடகை"))}{input("price", t("Price of one item", "ஒன்றின் விலை"))}{input("unit_cost", t("What one item cost you", "ஒன்று செய்ய ஆன செலவு"))}{input("orders_per_day", t("Sales on a usual day", "ஒரு நாள் வழக்கமான விற்பனை"), "")}</div></>,
    () => <><h2>{t("The lesson", "பாடம்")}</h2><fieldset className="field"><legend>{f.outcome === "closed" ? t("Why did it close?", "ஏன் மூடினீர்கள்?") : t("What made it hard?", "எது கடினமாக இருந்தது?")}</legend><p className="hint">{t("Choose any that apply.", "பொருந்துவதைத் தேர்வு செய்யுங்கள்.")}</p><div className="picks">{d.reasons.map(x => { const on = f.reasons?.includes(x); return <button type="button" key={x} aria-pressed={!!on} onClick={() => set("reasons", on ? f.reasons.filter(y => y !== x) : [...(f.reasons || []), x])}>{word(x, t)}</button>; })}</div></fieldset>
      {input("lesson", t("Your advice to someone starting today", "இன்று தொடங்குபவருக்கு உங்கள் அறிவுரை"))}</>,
    () => <><h2>{t("Is this right?", "இது சரியா?")}</h2><div className="review"><div><h3>{t("Your words", "உங்கள் வார்த்தைகள்")}</h3><Marked text={r.text} record={r.record} /><button type="button" className="textBtn" onClick={() => move(0)}>{t("Edit the words", "வார்த்தைகளை மாற்று")}</button></div>
        <div><h3>{t("What will be saved", "சேமிக்கப்படுவது")}</h3><dl className="facts">{d.fields.filter(k => (Array.isArray(f[k]) ? f[k].length : String(f[k] ?? "").trim())).map(k => <div key={k} className={doubt(k) ? "doubt" : ""}><dt>{fieldName(k, t)}</dt><dd>{k === "area" ? town(f[k], t) : show(k, CASH.includes(k) ? +clean(f[k]) : f[k], t)}</dd>{doubt(k) && note(k)}</div>)}</dl><button type="button" className="textBtn" onClick={() => move(1)}>{t("Edit the facts", "விவரங்களை மாற்று")}</button></div></div>
      <label className="tickRow"><input type="checkbox" checked={ok} onChange={e => setOk(e.target.checked)} />{t("I agree to share this story without my name.", "என் பெயர் இல்லாமல் இதைப் பகிரச் சம்மதிக்கிறேன்.")}</label>
      <label className="tickRow"><input type="checkbox" checked={mentor} onChange={e => setMentor(e.target.checked)} />{t("New founders may ask me for a paid 15-minute call.", "புதியவர்கள் என்னிடம் 15 நிமிடம் கட்டணத்துடன் பேசலாம்.")}</label>
      {ask && <div className="call warn" role="alert"><div><p>{t("These figures are far from what other owners told us. Are they right? ", "இந்த எண்கள் மற்றவர்கள் சொன்னதிலிருந்து வெகுதூரம். சரியா? ")}{ask.map(x => `${fieldName(x.field, t)}: ${show(x.field, x.value, t)}`).join(", ")}</p><div className="cta"><button type="button" className="btn primary" disabled={busy} onClick={() => { setAsk(null); send(true); }}>{t("Yes, send it", "ஆம், அனுப்பு")}</button><button type="button" className="btn line" onClick={() => move(2)}>{t("Let me fix it", "திருத்துகிறேன்")}</button></div></div></div>}</>,
  ];
  return <><PageHead tone="peach" art="talk" title={t("Your experience could save someone else's investment.", "உங்கள் அனுபவம் இன்னொருவரின் முதலீட்டைக் காப்பாற்றலாம்.")}><p>{t("A shop that closed teaches as much as one that grew. It takes about five minutes.", "மூடிய கடையும் வளர்ந்த கடையைப் போலவே கற்றுத்தரும். சுமார் ஐந்து நிமிடம்.")}</p></PageHead>
    <div className="shareForm"><ol className="stepsBar">{names.map((n, i) => <li key={n} className={i < step ? "done" : i === step ? "now" : ""} aria-current={i === step ? "step" : undefined}><i>{i < step ? <Check size={15} aria-hidden="true" /> : i + 1}</i><span>{n}</span></li>)}</ol>
      <form onSubmit={e => { e.preventDefault(); if (busy) return; step === 0 ? read() : step < 4 ? next() : ok && !ask && send(false); }} noValidate>{ai !== null && step > 0 && <p className={"aiTag aiRead" + (ai === "reading" ? " busy" : "")} role="status"><Sparkles size={16} aria-hidden="true" />{ai === "reading" ? t("The AI is reading your story for more facts. You can carry on.", "AI உங்கள் கதையை மேலும் படிக்கிறது. நீங்கள் தொடரலாம்.") : ai ? t(`The AI found ${ai} more ${ai === 1 ? "fact" : "facts"} in your words. Please check them.`, `AI உங்கள் வார்த்தைகளில் மேலும் ${ai} விவரம் கண்டது. சரிபாருங்கள்.`) : t("The AI read your story too and found nothing to add.", "AI படித்தது. சேர்க்க எதுவும் இல்லை.")}</p>}<motion.div key={step} initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.28 }}>{pages[step]()}</motion.div>
        <p role="alert" className="formError">{msg}</p>
        <div className="formNav">{step > 0 && <button type="button" className="btn line" onClick={() => move(step - 1)}><ArrowLeft size={18} aria-hidden="true" />{t("Back", "பின்")}</button>}{!ask && <button className="btn hot primary big" disabled={busy || (step === 4 && !ok)}>{busy ? t("Reading your story…", "படிக்கிறது…") : step === 4 ? <><HeartHandshake size={20} aria-hidden="true" />{t("Send to the team", "குழுவுக்கு அனுப்பு")}</> : <>{t("Next", "அடுத்து")}<ArrowRight size={18} aria-hidden="true" /></>}</button>}</div></form></div></>;
}
