import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation, useSearchParams } from "react-router-dom";
import { motion } from "motion/react";
import { api, money, SECTORS, speak, town, useApp, useMic, useStories, useTitle, word } from "../core.jsx";
import { Loading } from "../components/bits.jsx";
import { ChatInput, ChatMessage, MicButton, Typing } from "../components/Chat.jsx";
import { STEPS } from "../components/Journey.jsx";
import { useStoryModal } from "../components/Story.jsx";
import { ShopFront } from "../components/Town.jsx";

const LINKS = new RegExp(`^(${STEPS.map(x => x[6]).join("|")}|load practice days|my area is [A-Za-z ]{3,20})$`); // a link may only open these, never send free text
const ASK = [["How much should I sell daily?", "தினமும் எவ்வளவு விற்க வேண்டும்?"], ["Which area is best for my business?", "என் தொழிலுக்கு எந்த இடம் சிறந்தது?"], ["Is tailoring profitable in Salem?", "சேலத்தில் தையல் தொழில் லாபகரமானதா?"], ["Bakery or tea stall, which is better?", "பேக்கரி அல்லது டீ கடை, எது சிறந்தது?"], ["My loan was refused. What now?", "வங்கி கடன் தரவில்லை. என்ன செய்வது?"], ["How do I get more customers?", "வாடிக்கையாளர்களை எப்படிப் பெறுவது?"]];

export function Talk() {
  const { t, lang, me, heard, say: toast, refresh, err } = useApp(), { d } = useStories(), [open, modal] = useStoryModal();
  const [log, setLog] = useState(null), [busy, setBusy] = useState(false), [text, setText] = useState(""), [aloud, setAloud] = useState(false), [old, setOld] = useState(0);
  const [q, setQ] = useSearchParams(), { state } = useLocation(), box = useRef(null), lock = useRef(false), started = useRef(false), list = useRef(null);
  const [live, mic] = useMic(x => setText(v => (v + " " + x).trim())); // spoken text waits in the box so a wrong number can be fixed
  useTitle(t("Talk to Anubhav", "அனுபவுடன் பேசு"));
  // An answer the free AI is still writing: fetch what is ready and show it as it grows.
  const follow = useCallback(async ticket => {
    for (let miss = 0; miss < 8;) {
      const r = await api("/api/answer/" + encodeURIComponent(ticket)).catch(() => null);
      if (r) { miss = 0; setLog(l => l.map(m => (m.ticket === ticket ? { ...m, text: r.text, ticket: r.done ? undefined : ticket } : m))); if (r.done) return r.text; } else miss += 1;
      await new Promise(ok => setTimeout(ok, 500));
    }
    setLog(l => l.map(m => (m.ticket === ticket ? { ...m, text: m.text || t("The connection was lost. Please ask again.", "இணைப்பு துண்டிக்கப்பட்டது. மீண்டும் கேளுங்கள்."), ticket: undefined } : m)));
    return "";
  }, [t]);
  const send = useCallback(async (msg, quiet, label) => {
    if (lock.current || !msg.trim()) return;
    lock.current = true; setBusy(true);
    if (!quiet) setLog(l => [...(l || []), { who: "me", text: label || msg }]);
    try {
      const r = await api("/api/chat", { text: msg });
      heard(r.lang);
      setLog(l => [...(l || []), ...r.messages]);
      const said = [];
      for (const m of r.messages) said.push(m.ticket ? await follow(m.ticket) : m.text);
      if (aloud) speak(said.join("\n"), r.lang || lang, () => toast(t("This device has no Tamil voice installed.", "இந்தச் சாதனத்தில் தமிழ்க் குரல் இல்லை.")));
      refresh();
    } catch (e) { setLog(l => [...(l || []), { text: err(e) }]); if (!quiet) setText(msg); }
    lock.current = false; setBusy(false);
  }, [aloud, lang, heard, refresh, t, toast, err, follow]);
  useEffect(() => {
    if (started.current || !me) return; started.current = true;
    (async () => {
      const h = await api("/api/history").catch(() => ({ messages: [] })), asked = q.get("say"), want = LINKS.test(asked || "") ? asked : null;
      setLog(h.messages); setOld(h.messages.length); h.messages.filter(m => m.ticket).forEach(m => follow(m.ticket));
      const typed = typeof state?.ask === "string" ? state.ask : ""; // written on the home page, so it came from this person
      if (asked || typed) setQ({}, { replace: true, state: null });
      if (!h.messages.length) { if (!me.lang) await api("/api/profile", { lang }).catch(() => {}); await send("hi", true); if (typed) setText(typed); } else if (typed) await send(typed); else if (want) { const s = STEPS.find(x => x[6] === want); await send(want, false, s && t(s[2], s[3])); }
    })();
  }, [me]);
  // Follow the talk: show the newest answer from its first line, not its last.
  useEffect(() => {
    const el = list.current; if (!el || !log) return;
    const mine = el.querySelectorAll(".mine"), last = mine[mine.length - 1];
    if (log.length < 4 && !mine.length) el.scrollTop = 0;
    else if (log.length <= old && !busy) el.scrollTop = el.scrollHeight;
    else if (last && el.scrollHeight - last.offsetTop > el.clientHeight) el.scrollTo({ top: last.offsetTop - 16, behavior: "smooth" });
    else el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  }, [log, busy]);
  if (!log) return <Loading>{t("Gathering experiences…", "அனுபவங்களைச் சேகரிக்கிறது…")}</Loading>;
  const last = log[log.length - 1], p = me?.profile || {}, early = log.length < 4, tips = me?.joined ? ASK : [], asking = ["Preparing an answer…", "பதில் தயாராகிறது…"];
  const facts = [[t("Business", "தொழில்"), p.sector && word(p.sector, t)], [t("Area", "பகுதி"), p.home ? t("From home", "வீட்டிலிருந்து") : p.area && town(p.area, t)], [t("Savings", "சேமிப்பு"), p.savings != null && money(p.savings)]];
  return <div className="talk"><section className="chat" aria-label={t("Conversation", "உரையாடல்")}>
      <div className="log" ref={list} role="log" aria-live="polite">
        <header className={"welcome" + (early ? "" : " small")}><h1>{t("Vanakkam! I'm Anubhav.", "வணக்கம்! நான் அனுபவ்.")}</h1><p>{t("Tell me what business you are thinking about. Let's figure it out together.", "என்ன தொழில் நினைக்கிறீர்கள்? சேர்ந்து யோசிப்போம்.")}</p>
          {early && <div className="micHero"><MicButton big live={live} onClick={mic} /><span>{live ? t("I'm listening…", "கேட்கிறேன்…") : t("Tap and speak in Tamil or English", "தொட்டுத் தமிழில் பேசுங்கள்")}</span></div>}</header>
        {log.map((m, i) => <ChatMessage key={i} m={m} stories={d?.stories || []} onStory={open} fresh={i >= old} />)}
        {busy && !log.some(m => m.ticket) && <Typing>{t(...asking)}</Typing>}
        {!busy && last?.chips?.length > 0 && <div className="chips">{last.chips.map((c, i) => <motion.button type="button" key={c.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.04 * i }} onClick={() => send(c.send, false, c.label)}>{c.label}</motion.button>)}</div>}</div>
      {tips.length > 0 && <div className="tips" aria-label={t("Questions to try", "கேட்கலாம்")}>{tips.map(x => <button type="button" key={x[0]} disabled={busy} onClick={() => send(t(...x))}>{t(...x)}</button>)}</div>}
      <ChatInput {...{ text, setText, busy, live, onMic: mic, aloud, box }} setAloud={() => { if (aloud) window.speechSynthesis?.cancel(); setAloud(!aloud); }} onSend={() => { if (busy) return; const x = text; setText(""); send(x); }} /></section>
    <aside className="myPlan"><h2>{t("Your plan so far", "இதுவரை உங்கள் திட்டம்")}</h2><ShopFront kind={p.sector || SECTORS[0]} open={!!me?.joined} sign={p.shop || t("Your shop", "உங்கள் கடை")} />
      <dl>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v || t("Not told yet", "இன்னும் சொல்லவில்லை")}</dd></div>)}</dl>
      {me?.joined ? <ul className="papers"><li><a href="/report" target="_blank" rel="noopener">{t("Project report", "திட்ட அறிக்கை")}</a></li><li><a href="/csc" target="_blank" rel="noopener">{t("Registration sheet", "பதிவுத் தாள்")}</a></li></ul> : <p>{t("Answer a few questions and your shop opens.", "சில கேள்விகளுக்குப் பதில் சொன்னால் கடை திறக்கும்.")}</p>}
      <p className="hint">{t("Never type your Aadhaar or bank number here.", "ஆதார் அல்லது வங்கி எண்ணை இங்கே எழுத வேண்டாம்.")} <Link to="/privacy">{t("Privacy", "தனியுரிமை")}</Link></p></aside>{modal}</div>;
}
