import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BadgeCheck, Check, HandCoins, Headset, Lightbulb, MapPin, NotebookPen, TrendingUp, UserRoundPlus } from "lucide-react";
import { useApp } from "../core.jsx";

export const STEPS = [
  ["join", UserRoundPlus, "Join", "சேருங்கள்", "Tell Anubhav your business, area and savings, by voice or typing.", "உங்கள் தொழில், பகுதி, சேமிப்பைப் பேசிச் சொல்லுங்கள்.", "hi"],
  ["idea", Lightbulb, "Check the idea", "யோசனை சரியா?", "See who tried it nearby, who closed, and why.", "அருகில் யார் முயன்றார்கள், யார் மூடினார்கள், ஏன் என்று பாருங்கள்.", "check my idea"],
  ["place", MapPin, "Find a place", "இடம் தேடுங்கள்", "Compare ten areas of Salem on customers, rent and competition.", "சேலத்தின் பத்துப் பகுதிகளை ஒப்பிடுங்கள்.", "where should I start"],
  ["money", HandCoins, "Arrange money", "பணம் ஏற்பாடு", "Match what you're short of to loans and schemes, and practise the bank interview.", "கடன், அரசுத் திட்டங்கள், வங்கி நேர்காணல் பயிற்சி.", "money"],
  ["register", BadgeCheck, "Register", "பதிவு", "Udyam, FSSAI and GST in one short list, with a filled sheet for the service centre.", "Udyam, FSSAI, GST ஒரே பட்டியலில். சேவை மையத்துக்கான தாளும் தயார்.", "register"],
  ["mentor", Headset, "Talk to an owner", "அனுபவசாலியுடன் பேசுங்கள்", "Ask for a 15-minute call with someone who did it.", "அனுபவம் உள்ளவருடன் 15 நிமிடம் பேசக் கேளுங்கள்.", "talk to a mentor"],
  ["daily", NotebookPen, "Run it daily", "தினசரி நடத்துங்கள்", "Record each day's sales and spending in one line.", "தினமும் விற்பனையையும் செலவையும் ஒரே வரியில் பதியுங்கள்.", "daily accounts"],
  ["grow", TrendingUp, "Grow", "வளருங்கள்", "Sixty days of records become a loan file for the bank.", "அறுபது நாள் கணக்கு வங்கிக்கான கடன் கோப்பாகிறது.", "loan file"],
];
const goTo = (k, send, joined) => (k === "daily" ? "/app/accounts" : k === "place" ? "/app/places" : "/app/talk" + (joined && k !== "join" ? "?say=" + encodeURIComponent(send) : ""));

export function ProgressTimeline({ steps, joined }) {
  const { t } = useApp(), done = STEPS.filter(([k]) => steps[k]).length, next = Math.max(0, STEPS.findIndex(([k]) => !steps[k])), [at, setAt] = useState(next);
  useEffect(() => setAt(next), [next]);
  const [k, I, en, ta, den, dta, send] = STEPS[at], last = STEPS.reduce((m, [x], i) => (steps[x] ? i : m), -1);
  return <div className="journey" style={{ "--at": at }}>
    <ol style={{ "--fill": Math.max(0, last) / 7 }}>{STEPS.map(([key, J, e, a], i) => <li key={key} className={steps[key] ? "done" : i === next ? "next" : ""}><button type="button" aria-pressed={at === i} onClick={() => setAt(i)}><span className="dot">{steps[key] ? <Check aria-hidden="true" /> : <J aria-hidden="true" />}</span><span className="name">{t(e, a)}</span>{steps[key] && <span className="sr">{t("done", "முடிந்தது")}</span>}</button></li>)}</ol>
    <div className="stepNow" key={k}><span className="big" aria-hidden="true"><I /></span><div><h3>{at + 1}. {t(en, ta)}</h3><p>{t(den, dta)}</p></div>
      <div className="stepGo"><Link className={"btn " + (steps[k] ? "line" : "primary")} to={goTo(k, send, joined)}>{steps[k] ? t("Open again", "மீண்டும் திற") : t("Do this step", "இதைச் செய்")}<ArrowRight size={18} aria-hidden="true" /></Link><small>{done ? t(`${done} of 8 steps done`, `8 இல் ${done} படிகள் முடிந்தன`) : t("No steps done yet", "இன்னும் தொடங்கவில்லை")}</small></div></div></div>;
}
