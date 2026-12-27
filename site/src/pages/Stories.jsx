import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import { BookX } from "lucide-react";
import { ownFirst, tally, useApp, useStories, useTitle, word } from "../core.jsx";
import { BizPick, Bar, Empty, Failed, PageHead, Seg, Skeletons } from "../components/bits.jsx";
import { LessonsWeKeep, StoryCard, useStoryModal } from "../components/Story.jsx";

// One story from each business in turn, so the first rows show many kinds of shop.
const mixed = list => { const seen = {}; return list.map(s => [seen[s.sector] = (seen[s.sector] || 0) + 1, s]).sort((a, b) => a[0] - b[0]).map(x => x[1]); };

export function Stories() {
  const { t, lang } = useApp(), { d, failed, load } = useStories(), [open, modal] = useStoryModal(), [q] = useSearchParams();
  const [sector, setSector] = useState(q.get("business") || ""), [only, setOnly] = useState(q.get("only") || ""), [more, setMore] = useState({}), pickShop = x => { setSector(x); setMore({}); };
  useTitle(t("Owner stories", "கடைக்காரர் அனுபவங்கள்"));
  const all = [["", t("All", "எல்லாம்")]], list = (d?.stories || []).filter(s => (!sector || s.sector === sector) && (!only || s.outcome === only));
  const by = o => ownFirst(mixed(list.filter(s => s.outcome === o)), lang), why = tally(list).why, groups = [["running", t("Still open", "இன்னும் திறந்திருப்பவை"), t("What these owners do differently.", "இவர்கள் என்ன வித்தியாசமாகச் செய்கிறார்கள்."), by("running")], ["closed", t("Closed, and still teaching", "மூடியவை, இன்னும் கற்பிப்பவை"), t("Each of them tried first, so you don't have to pay for the same lesson.", "இவர்கள் முதலில் முயன்றார்கள். அதே பாடத்துக்கு நீங்கள் விலை கொடுக்க வேண்டாம்."), by("closed")]];
  return <><PageHead tone="ember" art="tiffin" title={t("Every shop has a story. Every story has a lesson.", "ஒவ்வொரு கடைக்கும் ஒரு கதை. ஒவ்வொரு கதைக்கும் ஒரு பாடம்.")} aside={<div className="cta"><Link className="btn ivory" to="/app/share">{t("Share yours", "உங்களுடையதைப் பகிருங்கள்")}</Link></div>}><p>{t("A lit shop is still running. A closed shutter still has something to teach.", "விளக்கு எரியும் கடை நடக்கிறது. மூடிய கடையும் பாடம் சொல்லும்.")}</p></PageHead>
    {d?.stories.some(s => s.origin === "demo") && <p className="notice">{t("These are sample stories, invented to test Anubhav. Real owners' stories appear here after our team reads them.", "இவை அனுபவைச் சோதிக்க உருவாக்கிய மாதிரி அனுபவங்கள். உண்மையான அனுபவங்கள் எங்கள் குழு படித்த பிறகு இங்கே வரும்.")}</p>}
    {failed ? <Failed retry={load} /> : !d ? <Skeletons n={6} say={t("Learning from local stories…", "உள்ளூர் அனுபவங்களிலிருந்து கற்கிறது…")} /> : <>
      {!sector && !only && <LessonsWeKeep list={d.stories} onOpen={open} />}
      <div className="filters"><BizPick label={t("Business", "தொழில்")} value={sector} onChange={pickShop} all={t("All businesses", "எல்லாத் தொழில்களும்")} /><Seg label={t("Outcome", "முடிவு")} value={only} onChange={setOnly} options={[...all, ["running", t("Running", "நடப்பவை")], ["closed", t("Closed", "மூடியவை")]]} /><span role="status">{t(`${list.length} ${list.length === 1 ? "story" : "stories"}`, `${list.length} அனுபவங்கள்`)}</span></div>
      {groups.map(([k, title, say, g]) => g.length > 0 && <section key={k} className={"shelf " + k}><header><h2>{title}</h2><p>{say}</p></header>
        <div className="storyGrid"><AnimatePresence mode="popLayout" initial={false}>{(more[k] ? g : g.slice(0, 10)).map((s, i) => <motion.div layout="position" key={s.id} className={i === 0 && g.length > 2 ? "wideOne" : ""} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }}><StoryCard s={s} onOpen={open} lead={i === 0 && g.length > 2} /></motion.div>)}</AnimatePresence></div>{g.length > 10 && !more[k] && <p className="moreStories"><button type="button" className="btn line" onClick={() => setMore({ ...more, [k]: true })}>{t(`Show all ${g.length}`, `${g.length} அனுபவங்களையும் காட்டு`)}</button></p>}
        {k === "closed" && why.length > 0 && <div className="whyShut"><h3>{t("What the closed shops blamed", "மூடிய கடைகள் சொன்ன காரணங்கள்")}</h3><ul className="reasons">{why.slice(0, 5).map(([r, n], x) => <li key={r}><span>{word(r, t)}</span><Bar v={(100 * n) / why[0][1]} tone="clay" delay={x * 70} /><b>{n}</b></li>)}</ul></div>}</section>)}
      {!list.length && <Empty icon={BookX} title={t("No stories match", "பொருந்தும் அனுபவம் இல்லை")}><p>{t("Try another business, or see them all.", "வேறு தொழிலைத் தேர்வு செய்யுங்கள்.")}</p><button className="btn line" onClick={() => { setSector(""); setOnly(""); }}>{t("Show all", "எல்லாம் காட்டு")}</button></Empty>}</>}{modal}</>;
}
