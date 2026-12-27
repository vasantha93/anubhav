import { useState } from "react";
import { motion } from "motion/react";
import { ExternalLink, Footprints, Mic, SendHorizontal, Sparkles, Square, TriangleAlert, Volume2, VolumeX } from "lucide-react";
import { canHear, useApp } from "../core.jsx";
import { Bar, Count, ExperienceMeter, Why } from "./bits.jsx";
import { Mark } from "./Mark.jsx";
import { Evidence } from "./Story.jsx";

export function MicButton({ live, onClick, big, children }) {
  const { t } = useApp();
  return <button type="button" className={"mic" + (live ? " live" : "") + (big ? " big" : "")} onClick={onClick} aria-pressed={live} aria-label={live ? t("Stop listening", "நிறுத்து") : t("Speak", "பேசு")}>{live ? <><span className="wave" aria-hidden="true"><i /><i /><i /><i /><i /></span>{big && <Square size={14} fill="currentColor" aria-hidden="true" />}</> : <Mic aria-hidden="true" />}{children}</button>;
}
const FACE = <span className="face" aria-hidden="true"><Mark light /></span>;

// The server sends plain text. Split it so a list looks like a list, and a first task or a warning stands out.
function Said({ text }) {
  return text.split("\n\n").map((p, i) => {
    const lines = p.split("\n"), first = lines[0], todo = /^(Do this first:|முதலில் இதைச் செய்யுங்கள்:)/.test(first), warn = /^Be careful|கவனம்:/.test(first);
    if (todo || warn) { const I = todo ? Footprints : TriangleAlert; return <p key={i} className={"call " + (todo ? "todo" : "warn")}><I size={20} aria-hidden="true" /><span>{p}</span></p>; }
    const out = []; let list = null;
    lines.forEach((l, k) => { const m = /^\s*[•]\s*(.*)/.exec(l); if (m) { if (!list) out.push(["ul", list = []]); list.push(m[1]); } else if (list && /^\s{2,}/.test(l)) list[list.length - 1] += "\n" + l.trim(); else { list = null; out.push(["p", l]); } });
    return <div key={i} className="para">{out.map(([k, v], n) => (k === "ul" ? <ul key={n}>{v.map((x, y) => <li key={y}>{x}</li>)}</ul> : <p key={n}>{v}</p>))}</div>;
  });
}

// Picks out the figures the server wrote in its sentences, so they can be seen at a glance. Nothing is worked out here.
function figures(m, t) {
  const a = /about ([\d,]+) ([a-z ]+?) a day to cover rent, and about ([\d,]+) a day to take home (₹[\d,]+)/.exec(m.text), b = /சுமார் ([\d,]+) (.+?) தேவை\. மாதம் (₹[\d,]+) கையில் வர சுமார் ([\d,]+)/.exec(m.text);
  const day = a ? { cover: a[1], one: a[2], earn: a[3], home: a[4] } : b ? { cover: b[1], one: b[2], earn: b[4], home: b[3] } : null, sum = (m.why || []).map(w => /₹([\d,]+) −[^₹]*₹([\d,]+) =[^₹]*₹([\d,]+)[^₹]*₹([\d,]+)/.exec(w)).find(Boolean);
  if (day) return { big: [[day.earn, t(`${day.one} a day to take home ${day.home} a month`, `${day.one} ஒரு நாளைக்கு, மாதம் ${day.home} கையில் வர`)], [day.cover, t("a day to break even", "ஒரு நாளைக்கு, சமநிலைக்கு")]], rows: sum ? [[t("Price of one", "ஒன்றின் விலை"), sum[1]], [t("Cost of one", "ஒன்றின் செலவு"), sum[2]], [t("Left from each", "ஒன்றில் மீதி"), sum[3]], [t("Rent a month", "மாத வாடகை"), sum[4]]].map(([k, v]) => [k, "₹" + v]) : [] };
  const g = m.links?.some(l => /myscheme/.test(l.url)) && m.text.split("\n")[0].match(/₹[\d,]+/g);
  return g?.length === 3 ? { big: [[g[0], t("needed to start", "தொடங்கத் தேவை")], [g[2], t("still to arrange", "இன்னும் ஏற்பாடு செய்ய வேண்டியது")]], rows: [[t("Your savings", "உங்கள் சேமிப்பு"), g[1]]] } : null;
}

export function ChatMessage({ m, stories, onStory, fresh }) {
  const { t } = useApp(), [all, setAll] = useState(false);
  if (m.who === "me") return <motion.div className="msg mine" initial={fresh && { opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>{m.text}</motion.div>;
  const list = (m.stories || []).map(id => stories.find(s => s.id === id)).filter(Boolean), bars = m.bars ? (all ? m.bars : m.bars.slice(0, 4)) : null, fig = figures(m, t);
  return <motion.div className="msg bot" initial={fresh && { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35 }}>{FACE}<div className={"body" + (m.ticket ? " writing" : "")}>{m.ticket && !m.text ? <p className="thinking"><span className="dots" aria-hidden="true"><i /><i /><i /></span>{t("Thinking about your question…", "உங்கள் கேள்வியை யோசிக்கிறேன்…")}</p> : <Said text={m.text} />}
    {m.ai && !m.ticket && <p className="aiTag"><Sparkles size={15} aria-hidden="true" />{t("AI answer. Please check it before you act.", "AI பதில். செயல்படும் முன் சரிபாருங்கள்.")}</p>}
    {fig && <div className="figs"><div>{fig.big.map(([v, l], i) => <p key={l} className={i ? "" : "main"}><b>{v}</b><span>{l}</span></p>)}</div>{fig.rows.length > 0 && <dl>{fig.rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>}</div>}
    {bars && <div className="cardIn"><h3>{t("Area scores, out of 100", "பகுதி மதிப்பெண், 100க்கு")}</h3><ul className="scoreRows">{bars.map((b, i) => <li key={b.name}><span>{b.name}</span><Bar v={b.score} delay={i * 50} /><b><Count to={b.score} /></b></li>)}</ul>{m.bars.length > 4 && <button type="button" className="textBtn" onClick={() => setAll(!all)}>{all ? t("Show fewer", "குறைவாகக் காட்டு") : t(`Show all ${m.bars.length}`, `${m.bars.length} பகுதிகளும்`)}</button>}</div>}
    {list.length > 0 && <div className="cardIn"><ExperienceMeter list={list} /></div>}
    {m.links?.length > 0 && <ul className="links">{m.links.map(l => <li key={l.url}><a href={l.url} target="_blank" rel="noopener noreferrer">{l.label}<ExternalLink size={15} aria-hidden="true" /></a></li>)}</ul>}
    {!m.ticket && (m.why?.length > 0 || list.length > 0) && <Why label={m.ai ? t("Where is this answer from?", "இந்தப் பதில் எங்கிருந்து?") : t("Why this recommendation?", "இந்தப் பரிந்துரை ஏன்?")}>{m.why?.length > 0 && <ul>{m.why.map(w => <li key={w}>{w}</li>)}</ul>}{list.length > 0 && <><b>{t("What the owners said", "கடைக்காரர்கள் சொன்னது")}</b><div className="quotes">{list.slice(0, 5).map(s => <Evidence key={s.id} s={s} onOpen={onStory} />)}</div></>}</Why>}</div></motion.div>;
}
export const Typing = ({ children }) => <div className="msg bot typing" role="status">{FACE}<div className="body"><span className="dots" aria-hidden="true"><i /><i /><i /></span>{children}</div></div>;

export function ChatInput({ text, setText, onSend, busy, live, onMic, aloud, setAloud, box }) {
  const { t } = useApp(), ok = canHear();
  return <form className={"sayBar" + (live ? " hearing" : "")} onSubmit={e => { e.preventDefault(); onSend(); }}>
    {live && <p className="hearNow" role="status">{t("I'm listening…", "கேட்கிறேன்…")}</p>}
    <div className="sayIn"><MicButton live={live} onClick={onMic} /><input ref={box} value={text} onChange={e => setText(e.target.value)} maxLength={1000} placeholder={live ? t("Speak now", "இப்போது பேசுங்கள்") : t("Ask a question", "கேள்வி கேளுங்கள்")} aria-label={t("Message", "செய்தி")} />
      <button type="button" className="iconBtn" aria-pressed={aloud} aria-label={t("Read answers aloud", "பதிலைப் படித்துக் காட்டு")} onClick={setAloud}>{aloud ? <Volume2 aria-hidden="true" /> : <VolumeX aria-hidden="true" />}</button>
      <button className="btn primary send" disabled={busy || !text.trim()} aria-label={t("Send", "அனுப்பு")}><SendHorizontal aria-hidden="true" /></button></div>
    {!ok && <p className="hint">{t("This browser can't take voice. Open Anubhav in Chrome or Edge to speak, or type here.", "இந்த உலாவியில் குரல் வேலை செய்யாது. Chrome அல்லது Edge பயன்படுத்துங்கள், அல்லது எழுதுங்கள்.")}</p>}</form>;
}
