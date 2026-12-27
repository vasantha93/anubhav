// Small shared pieces: buttons' helpers, meters, modal, tooltip, loaders, skeletons.
import { useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { animate, AnimatePresence, motion } from "motion/react";
import { ChevronDown, CircleHelp, CloudOff, X } from "lucide-react";
import { calm, kindOf, KINDS, SECTORS, useApp, word } from "../core.jsx";
import { Mark } from "./Mark.jsx";
import { Town } from "./Town.jsx";

const EASE = [0.2, 0.75, 0.2, 1];
export function Count({ to, fmt = n => Math.round(n).toLocaleString("en-IN") }) {
  const el = useRef(null), was = useRef(0), f = useRef(fmt), [first] = useState(() => fmt(to));
  f.current = fmt;
  useEffect(() => {
    const put = v => { if (el.current) el.current.textContent = f.current(v); };
    if (calm()) return put(to);
    const a = animate(was.current, to, { duration: 0.7, ease: "easeOut", onUpdate: v => { was.current = v; put(v); } });
    const end = setTimeout(() => { a.stop(); was.current = to; put(to); }, 900); // always lands on the true number
    return () => { a.stop(); clearTimeout(end); };
  }, [to]);
  return <span ref={el}>{first}</span>;
}
export const Reveal = ({ children, delay = 0, as = "div", ...p }) => { const M = motion[as]; return <M initial={{ opacity: 0, y: 22 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "0px 0px -8% 0px" }} transition={{ delay, duration: 0.55, ease: EASE }} {...p}>{children}</M>; };

export const PageHead = ({ title, children, aside, tone = "sage", art }) => <header className={"banner t-" + tone}><motion.div className="bannerText" initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, ease: EASE }}><h1>{title}</h1>{children}{aside}</motion.div><div className="bannerArt">{typeof art === "string" ? <Town crop={art} /> : art}</div></header>;
export const SectionHead = ({ title, children, id }) => <header className="sectionHead"><h2 id={id}>{title}</h2>{children}</header>;

export function Seg({ value, onChange, options, label }) {
  const id = useId();
  return <div className="seg" role="group" aria-label={label}>{options.map(([k, l]) => <button type="button" key={k} aria-pressed={value === k} onClick={() => onChange(k)}>{value === k && <motion.i layoutId={id} transition={{ type: "spring", stiffness: 480, damping: 38 }} />}<span>{l}</span></button>)}</div>;
}
// One list of every business, grouped by kind. `mine` adds a founder's own business that is not in the list.
export function BizPick({ value, onChange, all, other, mine, label, id }) {
  const { t } = useApp(), own = [mine, value].find(x => x && x !== "other" && !SECTORS.includes(x));
  return <span className="bizPick"><select id={id} value={value} onChange={e => onChange(e.target.value)} aria-label={label}>{all && <option value="">{all}</option>}{own && <option value={own}>{word(own, t)}</option>}
    {Object.entries(KINDS).map(([k, n]) => <optgroup key={k} label={t(...n)}>{SECTORS.filter(x => kindOf(x) === k).map(x => <option key={x} value={x}>{word(x, t)}</option>)}</optgroup>)}{other && <option value="other">{other}</option>}</select><ChevronDown size={18} aria-hidden="true" /></span>;
}
export const StatCard = ({ label, value, tone = "", note, tip }) => <div className={"stat " + tone}><span>{label}{tip && <Tip text={tip} />}</span><b>{value}</b>{note && <small>{note}</small>}</div>;

// Explains a money word. Opens on hover, focus and tap.
export function Tip({ text }) {
  const { t } = useApp(), id = useId(), [open, setOpen] = useState(false);
  return <span className="tip" onPointerEnter={() => setOpen(true)} onPointerLeave={() => setOpen(false)}>
    <button type="button" aria-label={t("What is this?", "இது என்ன?")} aria-describedby={open ? id : undefined} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onClick={() => setOpen(true)} onKeyDown={e => e.key === "Escape" && setOpen(false)}><CircleHelp size={16} aria-hidden="true" /></button>
    {open && <span role="tooltip" id={id}>{text}</span>}</span>;
}

// "Why am I seeing this?" The answer stays closed until asked for.
export function Why({ children, label }) {
  const { t } = useApp(), [open, setOpen] = useState(false), id = useId();
  const seen = () => { const el = document.getElementById(id); if (open && el?.closest(".log")) el.scrollIntoView({ block: "nearest", behavior: "smooth" }); };
  return <div className="whyBox"><button type="button" className="whyBtn" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>{label || t("Why am I seeing this?", "இது ஏன் காட்டப்படுகிறது?")}<ChevronDown size={17} aria-hidden="true" /></button>
    <AnimatePresence initial={false}>{open && <motion.div id={id} initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} onAnimationComplete={seen} transition={{ duration: 0.28, ease: EASE }} style={{ overflow: "hidden" }}><div className="whyIn">{children}</div></motion.div>}</AnimatePresence></div>;
}

// Experience meter: how many real records stand behind an answer. One mark per story.
export function ExperienceMeter({ list, note }) {
  const { t } = useApp(), run = list.filter(s => s.outcome === "running").length, n = list.length;
  if (!n) return <p className="meterNone">{t("No similar stories yet, so nothing here is based on experience.", "ஒத்த அனுபவம் இன்னும் இல்லை.")}</p>;
  const weak = n < 5, demo = list.some(s => s.origin === "demo");
  return <div className="meter"><div className="marks" aria-hidden="true">{[...list].sort((a, b) => (a.outcome < b.outcome ? 1 : -1)).map((s, i) => <i key={s.id} className={s.outcome} style={{ animationDelay: i * 35 + "ms" }} />)}</div>
    <p><b>{t(`Based on ${n} similar business ${n === 1 ? "story" : "stories"}`, `${n} ஒத்த தொழில் அனுபவங்களின் அடிப்படையில்`)}</b><span>{t(`${run} running, ${n - run} closed.`, `${run} நடக்கிறது, ${n - run} மூடியது.`)} {weak ? t("Too few to be sure.", "உறுதியாகச் சொல்லப் போதாது.") : t("A warning, not a prediction.", "இது எச்சரிக்கை, கணிப்பு அல்ல.")}{demo ? " " + t("Sample stories.", "மாதிரி அனுபவங்கள்.") : ""}</span>{note}</p></div>;
}

export function Modal({ title, onClose, children, wide }) {
  const { t } = useApp(), box = useRef(null), id = useId(), close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const was = document.activeElement, el = box.current;
    el.focus();
    document.body.style.overflow = "hidden";
    const key = e => {
      if (e.key === "Escape") close.current();
      if (e.key !== "Tab") return;
      const f = [...el.querySelectorAll("a[href],button:not(:disabled),input,select,textarea")];
      if (!f.length) return;
      if (e.shiftKey && (document.activeElement === f[0] || document.activeElement === el)) { e.preventDefault(); f.at(-1).focus(); } else if (!e.shiftKey && document.activeElement === f.at(-1)) { e.preventDefault(); f[0].focus(); }
    };
    addEventListener("keydown", key);
    return () => { removeEventListener("keydown", key); document.body.style.overflow = ""; was?.focus?.(); };
  }, []);
  return createPortal(<motion.div className="modalBack" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.18 }} onPointerDown={e => e.target === e.currentTarget && onClose()}>
    <motion.div ref={box} tabIndex={-1} className={"modal" + (wide ? " wide" : "")} role="dialog" aria-modal="true" aria-labelledby={id} initial={{ y: 36 }} animate={{ y: 0 }} exit={{ y: 24 }} transition={{ duration: 0.28, ease: EASE }}>
      <header><h2 id={id}>{title}</h2><button type="button" className="iconBtn" onClick={onClose} aria-label={t("Close", "மூடு")}><X aria-hidden="true" /></button></header>{children}</motion.div></motion.div>, document.body);
}

// The loader: a small shop at dusk. Its lights come on one after another, then the name appears.
export const ShopLoader = ({ size = 104 }) => <svg className="shopLoader" width={size} viewBox="0 0 120 84" aria-hidden="true">
  <path d="M10 26h100v54H10z" fill="#f2e3c4" /><path d="M10 20h100v7H10z" fill="#3d1a57" /><path d="M20 44h36v30H20zM64 44h36v30H64z" fill="#403444" />
  <g className="roll"><path d="M20 42h36v32H20zM64 42h36v32H64z" fill="#bab2bd" /><path d="M20 48h36M20 54h36M20 60h36M20 66h36M64 48h36M64 54h36M64 60h36M64 66h36" stroke="#8D9389" strokeWidth="1.500" /></g><path className="lamp l1" d="M20 44h36v30H20z" fill="#f5cc7a" /><path className="lamp l2" d="M64 44h36v30H64z" fill="#f5cc7a" />
  <path d="M26 66h24v8H26zM70 66h24v8H70z" fill="#a92a50" />{[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => <path key={i} d={`M${10 + i * 10} 34h10v9a5 5 0 0 1-10 0z`} fill={i % 2 ? "#fcf9fd" : "#ef5b7b"} />)}
  <path className="lamp l3" d="M34 21.500h52v4H34z" fill="#f5cc7a" /><path d="M4 80h112" stroke="#3d1a57" strokeWidth="3" strokeLinecap="round" /></svg>;
export const Loading = ({ children }) => { const { t } = useApp(); return <div className="loading" role="status"><ShopLoader /><b className="loadName"><Mark />{t("Anubhav", "அனுபவ்")}</b><span>{children || t("Gathering experiences…", "அனுபவங்களைச் சேகரிக்கிறது…")}</span></div>; };
export const Skeletons = ({ n = 6, say, className = "" }) => <><p className="loadSay" role="status">{say}</p><div className={"skeletons " + className} aria-hidden="true">{Array.from({ length: n }, (_, i) => <div key={i} className="skel"><i /><i /><i /></div>)}</div></>;
export function Failed({ retry }) {
  const { t } = useApp();
  return <div className="empty" role="alert"><CloudOff aria-hidden="true" /><div><h2>{t("This part couldn't load", "இந்தப் பகுதி திறக்கவில்லை")}</h2><p>{t("Check your connection, then try again.", "இணைப்பைச் சரிபார்த்து மீண்டும் முயலுங்கள்.")}</p>{retry && <button className="btn line" onClick={retry}>{t("Try again", "மீண்டும் முயல")}</button>}</div></div>;
}
export const Empty = ({ icon: I, title, children }) => <div className="empty"><I aria-hidden="true" /><div><h2>{title}</h2>{children}</div></div>;

export function CopyButton({ text, children }) {
  const { t, say } = useApp(), [done, setDone] = useState(false);
  const copy = () => navigator.clipboard?.writeText(text).then(() => { setDone(true); setTimeout(() => setDone(false), 1800); }, () => say(t("Couldn't copy. Select the text instead.", "நகலெடுக்க முடியவில்லை.")));
  return <button type="button" className="btn line" onClick={copy}>{done ? t("Copied", "நகலெடுத்தது") : children}</button>;
}
export const Bar = ({ v, tone = "", delay = 0 }) => <span className={"bar " + tone}><i style={{ width: Math.max(1, v) + "%", animationDelay: delay + "ms" }} /></span>;
