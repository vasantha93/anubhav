import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { api, money, useApp, useTitle } from "../core.jsx";
import { Loading, PageHead } from "../components/bits.jsx";
import { StoryCard, useStoryModal } from "../components/Story.jsx";

export function Team() {
  const { t, err, say } = useApp();
  const [d, setD] = useState(null), [msg, setMsg] = useState(""), [open, modal] = useStoryModal();
  const load = useCallback(() => api("/api/desk").then(setD).catch(e => setMsg(e.status === 403 ? t("Only the team can open this page.", "குழுவுக்கு மட்டும்.") : err(e))), [t, err]);
  useEffect(() => { load(); }, []);
  const act = (label, path, status, main) => <button className={"btn " + (main ? "primary" : "line")} onClick={() => api(path, { status }).then(() => { say(t("Done", "முடிந்தது")); load(); }).catch(e => say(err(e)))}>{label}</button>;
  useTitle(t("Team desk", "குழு"));
  if (msg) return <p className="formError">{msg}</p>;
  if (!d) return <Loading />;
  return <><PageHead tone="peach" art="counter" title={t("Team desk", "குழு")}><p>{t("Read each story before it joins the library.", "ஒவ்வொரு அனுபவத்தையும் படித்த பிறகே நூலகத்தில் சேர்க்கவும்.")}</p></PageHead><h2>{t("Stories waiting to be read", "படிக்கக் காத்திருக்கும் அனுபவங்கள்")}</h2>{!d.pending.length && <p className="quiet">{t("Nothing waiting.", "எதுவும் இல்லை.")}</p>}
    <div className="storyGrid"><AnimatePresence>{d.pending.map(s => <motion.div key={s.id} exit={{ opacity: 0, scale: 0.8 }}><StoryCard s={s} onOpen={open} /><div className="cta">{act(t("Approve", "ஏற்றுக்கொள்"), "/api/desk/story/" + s.id, "approved", true)}{act(t("Reject", "நிராகரி"), "/api/desk/story/" + s.id, "rejected")}</div></motion.div>)}</AnimatePresence></div>
    <h2>{t("Mentor calls", "வழிகாட்டி அழைப்புகள்")}</h2>{!d.calls.length && <p className="quiet">{t("No requests yet.", "இன்னும் கோரிக்கை இல்லை.")}</p>}
    {d.calls.map(k => <section className="panel" key={k.id}><b>{k.slot}: {k.status}{k.rating ? `, ${k.rating}/5` : ""}</b><p>{t("Story", "அனுபவம்")} {k.story}, {money(k.fee)}. {k.question}</p><div className="cta">{k.status === "requested" && <>{act(t("Storyteller agreed", "சம்மதித்தார்"), "/api/desk/call/" + k.id, "confirmed", true)}{act(t("Declined", "மறுத்தார்"), "/api/desk/call/" + k.id, "declined")}</>}{k.status === "confirmed" && act(t("Call finished", "பேசி முடிந்தது"), "/api/desk/call/" + k.id, "done", true)}</div></section>)}{modal}</>;
}
