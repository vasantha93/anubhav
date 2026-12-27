// The public front page. One long scroll, no app menu. Every figure and quote comes from the server's sample stories and area data.
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion, useMotionValueEvent, useScroll } from "motion/react";
import { ArrowRight } from "lucide-react";
import { calm, lessonOf, money, ownFirst, tally, town, useApp, usePlaces, useStories, useTitle, word } from "../core.jsx";
import { Bar, Failed, Loading, Reveal } from "../components/bits.jsx";
import { Footer, PublicNav } from "../components/Layout.jsx";
import { Sample, useStoryModal } from "../components/Story.jsx";
import { Pair, Town } from "../components/Town.jsx";

const EASE = [0.2, 0.75, 0.2, 1];
// Lessons in the reader's language come first. n picks a different one for each place on the page.
const choose = (list, lang, n = 0) => { const best = ownFirst(list.filter(s => s.record.lesson), lang); return best[n] || best[0]; };
const Up = ({ d = 0, ...p }) => <motion.div initial={{ opacity: 0, y: 22 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: d, duration: 0.7, ease: EASE }} {...p} />;

function Hero() {
  const { t } = useApp();
  return <section className="hero"><div className="heroTop"><Up><h1>{t("Don't start from zero.", "பூஜ்யத்தில் தொடங்க வேண்டாம்.")} <span>{t("Start from ", "தொடங்குங்கள், ")}<em>{t("experience.", "அனுபவத்தில்.")}</em></span></h1></Up>
      <Up d={0.12} className="heroSay"><p>{t("Learn from local owners who have already tried, and make your first business decision with confidence.", "ஏற்கனவே முயன்ற உள்ளூர் கடைக்காரர்களிடம் கற்று, உங்கள் முதல் தொழில் முடிவை நம்பிக்கையுடன் எடுங்கள்.")}</p>
        <div className="cta"><Link className="btn hot big" to="/app/talk">{t("Start your journey", "பயணத்தைத் தொடங்குங்கள்")}<ArrowRight className="go" size={20} aria-hidden="true" /></Link><Link className="btn clear big" to="/app/stories">{t("Read owner stories", "அனுபவங்களைப் படி")}</Link></div></Up></div>
    <motion.div className="heroStreet" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2, duration: 0.9, ease: EASE }}><Town night fit="xMidYMax slice" /></motion.div></section>;
}

function Problem({ stories, onOpen }) {
  const { t, lang } = useApp(), up = stories.filter(s => s.outcome === "running"), down = stories.filter(s => s.outcome === "closed");
  const Side = ({ list, all, open }) => { const s = choose(list, lang); return s && <><blockquote>“{lessonOf(s)}”</blockquote><p className="who">{t(`An owner in ${s.area}, ${open ? "still open" : "now closed"}, after ${s.record.months?.value} months.`, `${town(s.area, t)} கடைக்காரர், ${s.record.months?.value} மாதம், ${open ? "இன்னும் நடக்கிறது" : "மூடியது"}.`)} <Sample s={s} /></p><button type="button" className="textBtn" onClick={() => onOpen(s)}>{t("Read the whole story", "முழு அனுபவத்தைப் படி")}<ArrowRight size={18} aria-hidden="true" /></button></>; };
  return <section className="problem" id="about"><Reveal className="lede"><p>{t("First-time founders can find money advice and forms. What they rarely find is someone who has already opened the same shop, on the same kind of street, and will say what happened.", "முதல்முறை தொழில் தொடங்குபவருக்குப் பணம் பற்றிய அறிவுரையும் படிவங்களும் கிடைக்கும். அதே கடையை, அதே போன்ற தெருவில் திறந்து, நடந்ததைச் சொல்பவர் கிடைப்பது அரிது.")}</p></Reveal>
    <div className="halves"><div className="half day"><Reveal><h2>{t("Behind every open shop, there's a lesson.", "திறந்திருக்கும் ஒவ்வொரு கடைக்குப் பின்னும் ஒரு பாடம்.")}</h2></Reveal><Town crop="counter" /><Reveal className="halfSay"><Side list={up} open /></Reveal></div>
      <div className="half eve"><Reveal><h2>{t("Behind every closed shop, there's another.", "மூடிய ஒவ்வொரு கடைக்குப் பின்னும் இன்னொரு பாடம்.")}</h2></Reveal><Town crop="stitch" shut /><Reveal className="halfSay"><Side list={down} /></Reveal></div></div></section>;
}

function How({ stories, rows }) {
  const { t, lang } = useApp(), quote = choose(stories.filter(s => s.sector === "tailoring" && s.outcome === "closed"), lang);
  const list = [
    [t("Share your business idea", "உங்கள் யோசனையைச் சொல்லுங்கள்"), t("Speak or type, in Tamil or English. Say what you want to open, where, and how much you have saved.", "தமிழிலோ ஆங்கிலத்திலோ பேசுங்கள் அல்லது எழுதுங்கள். என்ன கடை, எங்கே, எவ்வளவு சேமிப்பு என்று சொல்லுங்கள்."),
      <div className="sayDemo"><p>{t("I want to start a tiffin centre", "டிபன் கடை தொடங்க விரும்புகிறேன்")}</p><p>{t("Which area are you thinking of?", "எந்தப் பகுதியை நினைக்கிறீர்கள்?")}</p></div>],
    [t("Discover the right location", "சரியான இடத்தைக் கண்டறியுங்கள்"), t("Compare ten Salem areas on customers, rent, competition and what happened to earlier shops.", "சேலத்தின் பத்துப் பகுதிகளை வாடிக்கையாளர், வாடகை, போட்டி, முந்தைய கடைகள் என ஒப்பிடுங்கள்."),
      rows && <ul className="rankDemo">{rows.slice(0, 3).map((r, i) => <li key={r.name}><span>{town(r.name, t)}</span><Bar v={r.score} delay={i * 90} /><b>{r.score}</b></li>)}</ul>],
    [t("Learn from local experiences", "உள்ளூர் அனுபவங்களிலிருந்து கற்றுக்கொள்ளுங்கள்"), t("Every answer shows the owners' own words behind it, so you can judge the advice yourself.", "ஒவ்வொரு பதிலும் கடைக்காரரின் சொந்த வார்த்தைகளைக் காட்டும். அறிவுரையை நீங்களே எடைபோடலாம்."),
      quote && <blockquote className="quoteDemo"><mark>{quote.record.lesson.evidence}</mark><small>{word(quote.sector, t)}, {town(quote.area, t)} <Sample s={quote} /></small></blockquote>],
    [t("Track your money and prepare for growth", "பணத்தைக் கண்காணித்து வளர்ச்சிக்குத் தயாராகுங்கள்"), t("Add each day's income and spending in a few seconds. Sixty days of records become a file you can show a bank.", "தினசரி வருமானத்தையும் செலவையும் சில நொடிகளில் சேருங்கள். அறுபது நாள் பதிவு வங்கிக்குக் காட்டும் கோப்பாகும்."),
      <div className="dayDemo" aria-hidden="true">{Array.from({ length: 60 }, (_, i) => <i key={i} style={{ animationDelay: i * 18 + "ms" }} className={i < 37 ? "on" : ""} />)}</div>]];
  return <section className="how" id="how"><Reveal><h2>{t("Experience becomes your ", "அனுபவம் உங்கள் ")}<em>{t("advantage.", "பலமாகிறது.")}</em></h2></Reveal>
    <ol>{list.map(([h, p, demo], i) => <Reveal as="li" key={h}><b className="num" aria-hidden="true">0{i + 1}</b><div><h3>{h}</h3><p>{p}</p></div><div className="demo">{demo}</div></Reveal>)}</ol></section>;
}

const NAME = { tiffin: ["Tiffin centres", "டிபன் கடைகள்"], tailoring: ["Tailoring shops", "தையல் கடைகள்"], "mobile repair": ["Mobile repair shops", "மொபைல் ரிப்பேர் கடைகள்"] };
function Tales({ stories, onOpen }) {
  const { t, lang } = useApp();
  const tale = (k, crop, cls) => { const all = stories.filter(s => s.sector === k), n = tally(all), s = choose(all.filter(x => x.outcome === (k === "tailoring" ? "running" : "closed")), lang, k === "tiffin" ? 1 : 0); if (!s) return null;
    return <Reveal as="article" className={"tale " + cls} key={k}><div className="taleArt"><Town crop={crop} /></div><div className="taleSay"><h3>{t(...NAME[k])}</h3><p className="count"><b>{n.running}</b>{t(` of ${n.n} still open`, ` / ${n.n} இன்னும் திறந்திருக்கின்றன`)}</p><blockquote>“{lessonOf(s)}”</blockquote>
      <p className="who">{word(s.sector, t)}, {town(s.area, t)}, {word(s.outcome, t)}. <Sample s={s} /></p><button type="button" className="textBtn" onClick={() => onOpen(s)}>{t("Read what happened", "என்ன நடந்தது?")}<ArrowRight size={18} aria-hidden="true" /></button></div></Reveal>; };
  return <section className="tales" id="stories"><header><Reveal><h2>{t("Someone on this street has already ", "இந்தத் தெருவில் ஒருவர் ஏற்கனவே ")}<em>{t("tried it.", "முயன்றுவிட்டார்.")}</em></h2></Reveal><p>{t(`${stories.length} sample stories, written to test Anubhav. They are not real testimonials. Real owners' stories will take their place.`, `அனுபவைச் சோதிக்க எழுதிய ${stories.length} மாதிரி அனுபவங்கள். இவை உண்மையான சாட்சியங்கள் அல்ல. உண்மையான அனுபவங்கள் பிறகு வரும்.`)}</p></header>
    <div className="taleRow">{tale("tiffin", "tiffin", "")}{tale("tailoring", "tailor", "")}{tale("mobile repair", "mobile", "")}</div>
    <p className="allTales"><Link className="btn primary big" to="/app/stories">{t("Explore all stories", "எல்லா அனுபவங்களும்")}<ArrowRight className="go" size={20} aria-hidden="true" /></Link></p></section>;
}

// Sixty days as sixty bricks. Scrolling lays them, and on day sixty the shop gets its awning.
function Money() {
  const { t } = useApp(), box = useRef(null), still = calm(), { scrollYProgress } = useScroll({ target: box, offset: ["start 85%", "end 75%"] }), [n, setN] = useState(still ? 60 : 0);
  useMotionValueEvent(scrollYProgress, "change", v => !still && setN(Math.max(0, Math.min(60, Math.round(v * 62)))));
  return <section className="moneyway"><div className="moneySay"><Reveal><h2>{t("Small records today. ", "இன்று சிறு பதிவுகள். ")}<em>{t("Bigger opportunities tomorrow.", "நாளை பெரிய வாய்ப்புகள்.")}</em></h2></Reveal>
      <p>{t("Banks trust a record more than a promise. Write down one day at a time. On day sixty, Anubhav puts it together as a file you can print and take to the bank. The bank still decides.", "வாக்குறுதியை விடப் பதிவை வங்கி நம்பும். ஒவ்வொரு நாளாக எழுதுங்கள். அறுபதாம் நாள் அனுபவ் அதை அச்சிடும் கோப்பாக்கும். முடிவு வங்கியுடையது.")}</p>
      <dl className="oneDay"><dt>{t("One day, as an example", "ஒரு நாள், உதாரணமாக")}</dt><div><dd>{t("Income", "வருமானம்")}</dd><dd>{money(2400)}</dd></div><div><dd>{t("Spending", "செலவு")}</dd><dd>− {money(1480)}</dd></div><div className="sum"><dd>{t("Left for the day", "அன்றைய மீதி")}</dd><dd>{money(920)}</dd></div></dl><Link className="btn primary big" to="/app/accounts">{t("See daily accounts", "தினசரி கணக்கைப் பார்")}</Link></div>
    <div className={"wall" + (n >= 60 ? " whole" : "")} ref={box} role="img" aria-label={t("Sixty daily records build a shop, one brick a day.", "அறுபது தினசரிப் பதிவுகள் ஒரு கடையைக் கட்டுகின்றன.")}><div className="wallTop"><span>{t("Loan file ready", "கடன் கோப்பு தயார்")}</span></div><div className="wallAwn">{Array.from({ length: 12 }, (_, i) => <i key={i} />)}</div>
      <div className="bricks">{Array.from({ length: 60 }, (_, i) => <i key={i} className={60 - i <= n ? "on" : ""} />)}</div><p><b>{n}</b>{t(" of 60 days", " / 60 நாட்கள்")}</p></div></section>;
}

export function Landing() {
  const { t } = useApp(), { d, failed, load } = useStories(), [open, modal] = useStoryModal(), stories = d?.stories || [], places = usePlaces("tiffin");
  useTitle("");
  return <div className="landing"><a className="skip" href="#main">{t("Skip to content", "உள்ளடக்கத்துக்குச் செல்")}</a><PublicNav /><main id="main" tabIndex={-1}><Hero />
    {failed ? <div className="wrap pad"><Failed retry={load} /></div> : !d ? <Loading /> : <><Problem stories={stories} onOpen={open} /><How stories={stories} rows={places.d?.rows} /><Tales stories={stories} onOpen={open} /></>}
    <Money />
    <section className="last"><div><Reveal><h2>{t("Your first business deserves an experienced beginning.", "உங்கள் முதல் தொழிலுக்கு அனுபவமுள்ள தொடக்கம் வேண்டும்.")}</h2></Reveal><p>{t("Learn from what others have already experienced. Start your journey with Anubhav.", "மற்றவர்களின் அனுபவத்திலிருந்து கற்றுக்கொள்ளுங்கள். அனுபவுடன் உங்கள் பயணத்தைத் தொடங்குங்கள்.")}</p><Link className="btn ivory big" to="/signup">{t("Get Started", "தொடங்குங்கள்")}<ArrowRight className="go" size={20} aria-hidden="true" /></Link></div><Pair /></section></main>
    <Footer />{modal}</div>;
}
