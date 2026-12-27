import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import { ArrowDownLeft, ArrowUpRight, FileText, Lock, NotebookPen, Trash2 } from "lucide-react";
import { api, money, useApp, useStories, useSummary, useTitle, word } from "../core.jsx";
import { BizPick, Count, Empty, Failed, Modal, PageHead, Reveal, SectionHead, Seg, Skeletons, StatCard } from "../components/bits.jsx";
import { Calculator } from "../components/Calculator.jsx";

const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const useDay = () => { const { lang } = useApp(); return (d, long) => new Date(d + "T00:00").toLocaleDateString(lang === "ta" ? "ta-IN" : "en-IN", long ? { day: "numeric", month: "long" } : { day: "numeric", month: "short" }); };

function DayChart({ days }) {
  const { t } = useApp(), day = useDay(), [at, setAt] = useState(null), [view, setView] = useState("chart");
  const list = days.slice(-30), top = Math.max(1, ...list.flatMap(d => [d.sales, d.spent])), step = [1, 1.5, 2, 3, 4, 5, 6, 8, 10].map(x => x * 10 ** Math.floor(Math.log10(top))).find(x => x >= top) || top;
  const d = at == null ? null : list[at], W = 720, H = 210, w = W / Math.max(list.length, 7), bw = Math.min(14, w / 2 - 2);
  const bar = (x, v, c, i) => { const h = (v / step) * H, r = Math.min(4, bw / 2, h); return v > 0 && <path className="grow" d={`M${x} ${H}v${r - h}a${r} ${r} 0 0 1 ${r} ${-r}h${bw - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${h - r}z`} fill={c} style={{ animationDelay: i * 10 + "ms" }} />; };
  return <section className="panel chart"><header><h2>{t("Income and spending by day", "தினசரி வருமானமும் செலவும்")}</h2><Seg label={t("View", "பார்வை")} value={view} onChange={setView} options={[["chart", t("Chart", "வரைபடம்")], ["table", t("Table", "அட்டவணை")]]} /></header>
    <p className="legend"><i className="in" />{t("Income", "வருமானம்")}<i className="out" />{t("Spending", "செலவு")}<output>{d ? `${day(d.day)}: ${money(d.sales)} / ${money(d.spent)}` : ""}</output></p>
    {view === "table" ? <div className="scroll"><table><thead><tr><th>{t("Day", "நாள்")}</th><th className="num">{t("Income", "வருமானம்")}</th><th className="num">{t("Spending", "செலவு")}</th></tr></thead><tbody>{[...list].reverse().map(x => <tr key={x.day}><td>{day(x.day)}</td><td className="num">{money(x.sales)}</td><td className="num">{money(x.spent)}</td></tr>)}</tbody></table></div>
      : <svg viewBox={`-88 -14 ${W + 96} ${H + 44}`} role="img" aria-label={t("Bar chart of daily income and spending. Choose Table for the numbers.", "தினசரி வருமானம், செலவு வரைபடம்.")} onPointerLeave={() => setAt(null)}>
        {[0, 0.5, 1].map(f => <g key={f}><line x1="0" x2={W} y1={H - f * H} y2={H - f * H} /><text x="-10" y={H - f * H + 5} textAnchor="end">{money(f * step)}</text></g>)}
        {list.map((x, i) => <g key={x.day}>{at === i && <rect x={i * w} width={w} height={H} className="hit on" />}{bar(i * w + w / 2 - bw - 1, x.sales, "var(--income)", i)}{bar(i * w + w / 2 + 1, x.spent, "var(--spend)", i)}{(i === 0 || i === list.length - 1 || (list.length > 12 && i === Math.floor(list.length / 2))) && <text x={i * w + w / 2} y={H + 24} textAnchor={i === 0 ? "start" : i === list.length - 1 && list.length > 6 ? "end" : "middle"}>{day(x.day)}</text>}<rect x={i * w} width={w} height={H} className="hit" onPointerEnter={() => setAt(i)} onClick={() => setAt(i)} /></g>)}</svg>}</section>;
}

function EntryForm({ kind, onClose, onSaved }) {
  const { t, err, say } = useApp(), today = iso(new Date()), [f, setF] = useState({ amount: "", item: "", day: today }), [bad, setBad] = useState({}), [ask, setAsk] = useState(null), [busy, setBusy] = useState(false), income = kind === "sale";
  const set = k => e => { setF({ ...f, [k]: e.target.value }); setBad({ ...bad, [k]: null }); setAsk(null); };
  const save = async (e, sure) => {
    e?.preventDefault();
    const amount = +f.amount.replace(/[₹,\s]/g, ""), b = {};
    if (!(amount > 0 && amount < 1e7)) b.amount = t("Enter an amount, like 2400.", "தொகையை எழுதுங்கள். உதாரணம்: 2400.");
    if (!f.item.trim()) b.item = income ? t("What did you sell?", "என்ன விற்றீர்கள்?") : t("What was it for?", "எதற்காக?");
    if (!f.day || f.day > today) b.day = t("Choose today or an earlier day.", "இன்று அல்லது முந்தைய நாளைத் தேர்வு செய்யுங்கள்.");
    setBad(b);
    if (Object.keys(b).length) return document.getElementById("e-" + Object.keys(b)[0])?.focus();
    setBusy(true);
    try { await api("/api/entries", { kind, item: f.item, amount, day: f.day, sure }); onSaved(); say(income ? t(`${money(amount)} income saved`, `${money(amount)} வருமானம் சேர்ந்தது`) : t(`${money(amount)} expense saved`, `${money(amount)} செலவு சேர்ந்தது`)); onClose(); }
    catch (x) { if (x.usual) setAsk({ amount, usual: x.usual }); else setBad({ form: err(x) }); }
    setBusy(false);
  };
  const row = (k, label, p) => <div className={"field" + (bad[k] ? " bad" : "")}><label htmlFor={"e-" + k}>{label}</label><input id={"e-" + k} value={f[k]} onChange={set(k)} aria-invalid={!!bad[k]} aria-describedby={"e-" + k + "h"} {...p} /><small id={"e-" + k + "h"}>{bad[k]}</small></div>;
  return <Modal title={income ? t("Add income", "வருமானம் சேர்") : t("Add expense", "செலவு சேர்")} onClose={onClose}><form onSubmit={save} noValidate>
    {row("amount", t("Amount in rupees", "தொகை, ரூபாயில்"), { inputMode: "decimal", className: "amount", placeholder: "0", autoComplete: "off" })}
    {row("item", income ? t("What you sold", "என்ன விற்றீர்கள்") : t("What you paid for", "எதற்குச் செலவு"), { maxLength: 40, placeholder: income ? t("meals", "சாப்பாடு") : t("rice", "அரிசி") })}
    {row("day", t("Date", "தேதி"), { type: "date", max: today })}
    {ask ? <div className="call warn" role="alert"><div><p>{t(`You usually pay about ${money(ask.usual)} for this. Is ${money(ask.amount)} right?`, `இதற்கு வழக்கமாக சுமார் ${money(ask.usual)}. ${money(ask.amount)} சரியா?`)}</p><div className="cta"><button type="button" className="btn primary" onClick={() => save(null, true)}>{t("Yes, save it", "ஆம், சேமி")}</button><button type="button" className="btn line" onClick={() => { setAsk(null); document.getElementById("e-amount").focus(); }}>{t("Let me fix it", "திருத்துகிறேன்")}</button></div></div></div>
      : <button className="btn primary big full" disabled={busy}>{busy ? t("Saving…", "சேமிக்கிறது…") : t("Save", "சேமி")}</button>}<p role="alert" className="formError">{bad.form}</p></form></Modal>;
}

export function Accounts() {
  const { t, me, say, err } = useApp(), { d: s, failed, load } = useSummary(), [form, setForm] = useState(null), [all, setAll] = useState(false), day = useDay(), today = iso(new Date()), { d: lib } = useStories(), [pick, setPick] = useState(null), sector = pick || me?.profile?.sector || "tiffin";
  useTitle(t("Daily accounts", "தினசரி கணக்கு"));
  const month = useMemo(() => (s?.days || []).filter(d => d.day.slice(0, 7) === today.slice(0, 7)).reduce((m, d) => ({ sales: m.sales + d.sales, spent: m.spent + d.spent, n: m.n + 1 }), { sales: 0, spent: 0, n: 0 }), [s]);
  if (failed) return <Failed retry={load} />;
  if (!s) return <Skeletons n={4} say={t("Understanding your numbers…", "உங்கள் எண்களைப் புரிந்துகொள்கிறது…")} />;
  const now = s.days.find(d => d.day === today) || { sales: 0, spent: 0 }, left = now.sales - now.spent, n = Math.min(60, s.recorded), real = s.entries.some(e => !e.demo), groups = [];
  s.entries.forEach(e => { const g = groups.at(-1); if (g?.day === e.day) g.list.push(e); else groups.push({ day: e.day, list: [e] }); });
  const undo = async () => { try { await api("/api/entries/undo", {}); load(); say(t("Latest entry removed", "கடைசிக் குறிப்பு நீக்கப்பட்டது")); } catch (e) { say(err(e)); } };
  const papers = [["/report", "Project report", "திட்ட அறிக்கை", me?.joined], ["/csc", "Registration sheet", "பதிவுத் தாள்", me?.joined], [s.menu, "My menu page", "என் மெனு பக்கம்", s.menu]];
  return <><PageHead tone="gold" art="counter" title={t("Small daily records. Bigger opportunities.", "சிறு தினசரிப் பதிவுகள். பெரிய வாய்ப்புகள்.")} aside={<div className="cta"><button type="button" className="btn primary" onClick={() => setForm("sale")}><ArrowDownLeft size={19} aria-hidden="true" />{t("Add income", "வருமானம் சேர்")}</button><button type="button" className="btn line" onClick={() => setForm("expense")}><ArrowUpRight size={19} aria-hidden="true" />{t("Add expense", "செலவு சேர்")}</button></div>}><p>{t("Type an entry here, or tell Anubhav the whole day in one sentence.", "இங்கே எழுதுங்கள், அல்லது அனுபவிடம் ஒரே வாக்கியத்தில் சொல்லுங்கள்.")} <Link to={me?.joined ? "/app/talk?say=daily+accounts" : "/app/talk"}>{t("Say it instead", "பேசிச் சொல்")}</Link></p></PageHead>
    {s.practice && <p className="notice">{t("These accounts include practice days, not real sales. Say “undo” in Talk to clear them.", "இதில் பயிற்சி நாட்கள் உள்ளன, உண்மை விற்பனை அல்ல. நீக்க, பேசும் பக்கத்தில் “undo” என்று சொல்லுங்கள்.")}</p>}
    <section className="today" aria-label={t("Today", "இன்று")}><h2>{t("Today", "இன்று")}, {day(today, true)}</h2><div><StatCard label={t("Income", "வருமானம்")} tone="in" value={<Count to={now.sales} fmt={money} />} /><StatCard label={t("Spending", "செலவு")} tone="out" value={<Count to={now.spent} fmt={money} />} /><StatCard label={left < 0 ? t("Short by", "பற்றாக்குறை") : t("Profit", "லாபம்")} tone={left < 0 ? "minus" : "plus"} value={<Count to={Math.abs(left)} fmt={money} />} tip={t("Income minus spending. Rent counts only on the day you enter it.", "வருமானத்திலிருந்து செலவு கழித்தது. வாடகையைப் பதியும் நாளில் மட்டும் சேரும்.")} /></div></section>
    <Reveal as="section" className="sixty"><div><h2>{t("Sixty days to a loan file", "அறுபது நாளில் கடன் கோப்பு")}</h2><p className="figure"><Count to={n} /><small>{t(" of 60 days recorded", " / 60 நாட்கள் பதிவு")}</small></p>
        <p>{s.practice ? t("Practice days are counted, so this file is only a sample.", "பயிற்சி நாட்களும் சேர்ந்துள்ளன. கோப்பு ஒரு மாதிரி மட்டுமே.") : n >= 60 ? t("Your file is ready to print and take to the bank. The bank decides the loan.", "கோப்பு தயார். அச்சிட்டு வங்கிக்குக் கொண்டு செல்லலாம். முடிவு வங்கியுடையது.") : t(`${60 - n} more days and you can print a report a bank can read.`, `இன்னும் ${60 - n} நாட்களில் வங்கிக்கான அறிக்கையை அச்சிடலாம்.`)}</p>
        {n >= 60 && me?.joined ? <a className="btn primary" href="/loan-file" target="_blank" rel="noopener"><FileText size={19} aria-hidden="true" />{s.practice ? t("Open sample loan file", "மாதிரிக் கடன் கோப்பு") : t("Open loan file", "கடன் கோப்பைத் திற")}</a> : <span className="btn line off"><Lock size={17} aria-hidden="true" />{t("Opens at 60 days", "60 நாட்களில் திறக்கும்")}</span>}</div>
      <div className="dayGrid" role="img" aria-label={t(`${n} of 60 days`, `60 இல் ${n} நாட்கள்`)}>{Array.from({ length: 60 }, (_, i) => <i key={i} className={i < n ? "on" : ""} style={{ animationDelay: i * 10 + "ms" }} />)}</div></Reveal>
    {!s.recorded ? <Empty icon={NotebookPen} title={t("No entries yet", "இன்னும் பதிவு இல்லை")}><p>{t("Start with one sale from today. Or load practice days to see how a full book looks.", "இன்றைய ஒரு விற்பனையுடன் தொடங்குங்கள். அல்லது பயிற்சி நாட்களை ஏற்றிப் பாருங்கள்.")}</p><div className="cta"><button type="button" className="btn primary" onClick={() => setForm("sale")}>{t("Add today's first sale", "முதல் விற்பனையைச் சேர்")}</button>{me?.joined && <Link className="btn line" to="/app/talk?say=load+practice+days">{t("Load practice days", "பயிற்சி நாட்களை ஏற்று")}</Link>}</div></Empty> : <>
      <section className="monthly"><h2>{new Date().toLocaleDateString(t("en-IN", "ta-IN"), { month: "long", year: "numeric" })}</h2><StatCard label={t("Income", "வருமானம்")} tone="in" value={money(month.sales)} /><StatCard label={t("Spending", "செலவு")} tone="out" value={money(month.spent)} /><StatCard label={t("Left", "மீதி")} tone={month.sales < month.spent ? "minus" : "plus"} value={money(month.sales - month.spent)} /><StatCard label={t("Days recorded", "பதிவான நாட்கள்")} value={month.n} /></section>
      <DayChart days={s.days} />
      <section className="panel history"><header><h2>{t("Latest entries", "சமீபத்திய குறிப்புகள்")}</h2>{real && <button type="button" className="textBtn" onClick={undo}><Trash2 size={17} aria-hidden="true" />{t("Remove the last one", "கடைசியை நீக்கு")}</button>}</header>{(all ? groups : groups.slice(0, 4)).map(g => <div key={g.day}><h3>{g.day === today ? t("Today", "இன்று") : day(g.day, true)}</h3><ul>{g.list.map((e, i) => <li key={i} className={e.kind}><span className="way" aria-hidden="true">{e.kind === "sale" ? <ArrowDownLeft size={17} /> : e.kind === "waste" ? <Trash2 size={16} /> : <ArrowUpRight size={17} />}</span><span>{e.item}{e.qty ? ` × ${e.qty}` : ""}{e.demo ? <span className="sample">{t("practice", "பயிற்சி")}</span> : null}</span><b>{e.kind === "waste" ? t("wasted", "வீணானது") : (e.kind === "sale" ? "+ " : "− ") + money(e.amount)}</b></li>)}</ul></div>)}{groups.length > 4 && <button type="button" className="textBtn" onClick={() => setAll(!all)}>{all ? t("Show fewer days", "குறைவாகக் காட்டு") : t("Show more days", "மேலும் நாட்களைக் காட்டு")}</button>}</section></>}
    <section className="papersBox"><h2>{t("Papers you can print", "அச்சிடக்கூடிய ஆவணங்கள்")}</h2><ul className="papers">{papers.map(([href, en, ta, ok]) => <li key={en}>{ok ? <a href={href} target="_blank" rel="noopener"><FileText size={19} aria-hidden="true" />{t(en, ta)}</a> : <span><Lock size={17} aria-hidden="true" />{t(en, ta)}<small>{en === "My menu page" ? t("Ask for “my menu link” in Talk", "பேசும் பக்கத்தில் “my menu link” என்று கேளுங்கள்") : t("Answer the first questions in Talk", "முதல் கேள்விகளுக்குப் பதில் சொல்லுங்கள்")}</small></span>}</li>)}</ul></section>
    {lib && <section className="plan" id="plan"><SectionHead title={t("How much must I sell to survive?", "கடை தாங்க எவ்வளவு விற்க வேண்டும்?")}><BizPick label={t("Business", "தொழில்")} value={sector} mine={me?.profile?.sector} onChange={setPick} /></SectionHead><Calculator stories={lib.stories} sector={sector} /></section>}
    <AnimatePresence>{form && <EntryForm key={form} kind={form} onClose={() => setForm(null)} onSaved={load} />}</AnimatePresence></>;
}
