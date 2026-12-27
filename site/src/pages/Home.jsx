// The signed-in home: ask something, see where you are, and pick up the next piece of work.
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "motion/react";
import { ArrowRight, SendHorizontal } from "lucide-react";
import { lessonOf, money, ownFirst, town, useApp, useStories, useSummary, useTitle, word } from "../core.jsx";
import { Bar, Reveal } from "../components/bits.jsx";
import { ProgressTimeline } from "../components/Journey.jsx";
import { Sample, useStoryModal } from "../components/Story.jsx";
import { ShopFront, Town } from "../components/Town.jsx";

export function Home() {
  const { t, me, lang } = useApp(), nav = useNavigate(), sector = me?.profile?.sector || "tiffin", sum = useSummary().d, { d: lib } = useStories(), [open, modal] = useStoryModal(), [text, setText] = useState("");
  useTitle(t("Home", "முகப்பு"));
  const first = me?.user?.name.split(" ")[0];
  const list = (lib?.stories || []).filter(s => s.sector === sector && s.record.lesson), pick = o => { return ownFirst(list.filter(s => s.outcome === o), lang)[0]; }, tales = [pick("closed"), pick("running")].filter(Boolean);
  const days = sum?.days || [], last = days.at(-1), n = Math.min(60, sum?.recorded || 0);
  const ask = e => { e.preventDefault(); if (text.trim()) nav("/app/talk", { state: { ask: text.trim() } }); };
  return <div className="deskHome"><section className="hello"><motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }}><h1>{t("Vanakkam! Let's build your business.", "வணக்கம்! உங்கள் தொழிலை உருவாக்குவோம்.")}</h1>
        <p>{me?.joined ? t(`${first}, your ${word(sector, t).toLowerCase()} plan is open. Ask anything about it, or pick up where you left off.`, `${first}, உங்கள் ${word(sector, t)} திட்டம் தயாராக உள்ளது. எதையும் கேளுங்கள், அல்லது விட்ட இடத்திலிருந்து தொடருங்கள்.`) : t(`${first}, tell Anubhav what you want to open. It answers from people who ran the same business in Salem.`, `${first}, என்ன கடை திறக்க விரும்புகிறீர்கள் என்று சொல்லுங்கள். சேலத்தில் அதே தொழில் செய்தவர்களின் அனுபவத்திலிருந்து பதில் வரும்.`)}</p>
        <form className="askBox" onSubmit={ask}><input value={text} onChange={e => setText(e.target.value)} maxLength={1000} aria-label={t("Ask Anubhav", "அனுபவிடம் கேளுங்கள்")} placeholder={me?.joined ? t("How much should I sell daily?", "தினமும் எவ்வளவு விற்க வேண்டும்?") : t("I want to start a tiffin centre", "டிபன் கடை தொடங்க விரும்புகிறேன்")} /><button className="btn hot send" disabled={!text.trim()} aria-label={t("Send", "அனுப்பு")}><SendHorizontal aria-hidden="true" /></button></form>
        <Link className="btn ivory" to="/app/talk">{t("Talk to Anubhav", "அனுபவுடன் பேசு")}<ArrowRight className="go" size={18} aria-hidden="true" /></Link></motion.div><Town crop="talk" /></section>
    <section className="path"><h2>{t("Your business journey", "உங்கள் தொழில் பயணம்")}</h2><ProgressTimeline steps={sum?.steps || {}} joined={me?.joined} /></section>
    <div className="deskOne"><Reveal as="section" className="deskMoney"><h2>{t("Your accounts", "உங்கள் கணக்கு")}</h2>{last ? <><p>{t("Last day recorded: ", "கடைசியாகப் பதிந்த நாள்: ")}{new Date(last.day + "T00:00").toLocaleDateString(lang === "ta" ? "ta-IN" : "en-IN", { day: "numeric", month: "long" })}{sum.practice && <span className="sample">{t("includes practice days", "பயிற்சி நாட்களும் உள்ளன")}</span>}</p><p className="spotName">{money(last.sales - last.spent)}</p><p>{t(`left from ${money(last.sales)} income after ${money(last.spent)} spending`, `மீதி. வருமானம் ${money(last.sales)}, செலவு ${money(last.spent)}`)}</p><div className="toSixty"><Bar v={(n / 60) * 100} /><span>{t(`${n} of 60 days towards your loan file`, `கடன் கோப்புக்கு 60 இல் ${n} நாட்கள்`)}</span></div></>
        : <><p className="spotName">{t("Day one", "முதல் நாள்")}</p><p>{t("Write down today's first sale. Sixty days of records become a file for the bank.", "இன்றைய முதல் விற்பனையை எழுதுங்கள். அறுபது நாள் பதிவு வங்கிக்கான கோப்பாகும்.")}</p></>}<Link className="more" to="/app/accounts">{last ? t("Open accounts", "கணக்கைத் திற") : t("Add the first entry", "முதல் பதிவைச் சேர்")}<ArrowRight size={18} aria-hidden="true" /></Link></Reveal></div>
    {tales.length > 0 && <section className="deskTales"><header><h2>{t("Worth hearing today", "இன்று கேட்க வேண்டியவை")}</h2><Link className="more" to="/app/stories">{t("All stories", "எல்லா அனுபவங்களும்")}<ArrowRight size={18} aria-hidden="true" /></Link></header>
      {tales.map(s => <Reveal as="article" key={s.id}><ShopFront kind={s.sector} open={s.outcome === "running"} sign={town(s.area, t)} /><div><blockquote>“{lessonOf(s)}”</blockquote><p>{word(s.sector, t)}, {town(s.area, t)}, {word(s.outcome, t)}. <Sample s={s} /></p><button type="button" className="textBtn" onClick={() => open(s)}>{t("Read the whole story", "முழு அனுபவத்தைப் படி")}<ArrowRight size={18} aria-hidden="true" /></button></div></Reveal>)}</section>}{modal}</div>;
}
