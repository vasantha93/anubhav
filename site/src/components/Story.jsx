import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, Quote } from "lucide-react";
import { kindOf, fieldName, lessonOf, ordered, ownFirst, show, town, useApp, word } from "../core.jsx";
import { Modal } from "./bits.jsx";
import { ShopFront } from "./Town.jsx";

export const Sample = ({ s }) => { const { t } = useApp(); return s && s.origin !== "demo" ? null : <span className="sample">{t("Sample story", "மாதிரி அனுபவம்")}</span>; };
export const Status = ({ s }) => { const { t } = useApp(); return <span className={"status " + s.outcome}>{s.outcome === "running" ? t("Still running", "இன்னும் நடக்கிறது") : t("Closed, but not forgotten", "மூடியது, மறக்கப்படவில்லை")}</span>; };

// The original words behind a piece of advice, with the business and the story they came from
export function Evidence({ s, onOpen, field }) {
  const { t } = useApp(), r = s.record, said = field ? r[field]?.evidence : r.reasons?.evidence || r.lesson?.evidence || r.outcome?.evidence;
  return said ? <figure className={"evidence " + s.outcome}><blockquote><mark>{said}</mark></blockquote><figcaption><button type="button" className="textBtn" onClick={() => onOpen(s)}>{word(s.sector, t)}, {town(s.area, t)}</button><span>{word(s.outcome, t)}, {s.origin === "demo" ? t(`sample story ${s.id}`, `மாதிரி அனுபவம் ${s.id}`) : t(`story ${s.id}`, `அனுபவம் ${s.id}`)}</span></figcaption></figure> : null;
}

// Shows the owner's words, with every phrase a fact was taken from marked
export function Marked({ text, record, hot }) {
  const evs = Object.entries(record).map(([k, r]) => [text.indexOf(r.evidence), r.evidence, k]).filter(x => x[0] >= 0).sort((a, b) => a[0] - b[0]);
  const out = []; let at = 0;
  evs.forEach(([i, e]) => { if (i < at) return; const keys = evs.filter(x => x[1] === e).map(x => x[2]); out.push(text.slice(at, i), <mark key={i} className={hot && keys.includes(hot) ? "hot" : ""}>{e}</mark>); at = i + e.length; });
  return <p className="marked">{out}{text.slice(at)}</p>;
}

export function StoryCard({ s, onOpen, lead }) {
  const { t } = useApp(), r = s.record, months = r.months?.value, lesson = lessonOf(s);
  return <article className={"storyCard " + (lead ? "lead " : "") + "g-" + kindOf(s.sector) + " " + s.outcome}><ShopFront kind={s.sector} open={s.outcome === "running"} sign={town(s.area, t)} />
    <div><Status s={s} /><h3><button type="button" onClick={() => onOpen(s)}>{word(s.sector, t)}, {town(s.area, t)}</button></h3>
      <p>{lesson ? <>{t("Lesson: ", "பாடம்: ")}{lesson}</> : s.text.split(/(?<=\.)\s/)[0]}</p>
      <footer>{months && <span>{t(`${months} months`, `${months} மாதம்`)}</span>}<Sample s={s} /></footer></div></article>;
}

export function StoryDetail({ s, onClose }) {
  const { t } = useApp(), [hot, setHot] = useState(null);
  const facts = ordered(s.record).filter(([k]) => !["sector", "area", "outcome", "lesson"].includes(k)), lesson = lessonOf(s);
  return <Modal wide title={`${word(s.sector, t)}, ${town(s.area, t)}`} onClose={onClose}>
    <p className="tags"><Status s={s} /><Sample s={s} /></p>
    <div className="detail"><section><h3>{t("In the owner's words", "கடைக்காரரின் வார்த்தைகள்")}</h3><Marked text={s.text} record={s.record} hot={hot} /><p className="hint">{t("Marked words are where each fact came from. Point at a fact to find it.", "குறியிட்ட வார்த்தைகளிலிருந்து விவரங்கள் எடுக்கப்பட்டன.")}</p></section>
      <section><h3>{t("The facts", "விவரங்கள்")}</h3><dl className="facts">{facts.map(([k, v]) => <div key={k} tabIndex={0} onPointerEnter={() => setHot(k)} onPointerLeave={() => setHot(null)} onFocus={() => setHot(k)} onBlur={() => setHot(null)}><dt>{fieldName(k, t)}</dt><dd>{show(k, v.value, t)}</dd></div>)}</dl></section></div>
    {lesson && <blockquote className={"lesson " + s.outcome}><Quote aria-hidden="true" /><div><b>{t("What this owner would tell you", "இவர் உங்களுக்குச் சொல்வது")}</b><p>{lesson}</p></div></blockquote>}
    <p className="cta"><Link className="btn primary" to="/app/talk" onClick={onClose}>{t("Ask Anubhav about my plan", "என் திட்டத்தைப் பற்றிக் கேட்க")}</Link></p></Modal>;
}
// Holds the open story for a page
export function useStoryModal() {
  const [s, open] = useState(null);
  return [open, <AnimatePresence key="story">{s && <StoryDetail key={s.id} s={s} onClose={() => open(null)} />}</AnimatePresence>];
}

// The Lessons We Keep: one closed shop, its lesson, and the words around it
export function LessonsWeKeep({ list, onOpen }) {
  const { t, lang } = useApp(), kept = ownFirst(list.filter(s => s.outcome === "closed" && s.record.lesson), lang), [i, setI] = useState(0);
  if (!kept.length) return null;
  const s = kept[i % kept.length], r = s.record, why = (r.reasons?.value || []).map(x => word(x, t)).join(", ");
  return <section className="kept" aria-labelledby="kept"><div className="keptShop"><ShopFront kind={s.sector} open={false} sign={town(s.area, t)} /></div>
    <div><h2 id="kept">{t("The lessons we keep", "நாம் காக்கும் பாடங்கள்")}</h2>
      <motion.div key={s.id} initial={{ opacity: 0, x: 18 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.35 }} aria-live="polite"><blockquote>“{r.lesson.evidence}”</blockquote>
        <p>{word(s.sector, t)}, {town(s.area, t)}. {r.months ? t(`Closed after ${r.months.value} months.`, `${r.months.value} மாதத்தில் மூடியது.`) : ""} {why && <>{t("Reason: ", "காரணம்: ")}{why}.</>} <Sample s={s} /></p></motion.div>
      <div className="cta"><button type="button" className="btn line" onClick={() => onOpen(s)}>{t("Read the whole story", "முழு அனுபவத்தைப் படி")}</button><button type="button" className="textBtn" onClick={() => setI(i + 1)}>{t("Another lesson", "அடுத்த பாடம்")}<ArrowRight size={18} aria-hidden="true" /></button></div></div></section>;
}
