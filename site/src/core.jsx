import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Check } from "lucide-react";
import catalog from "../../data/businesses.json"; // the same list the server uses

// ---------- server
export async function api(path, data) {
  let r;
  try {
    r = await fetch(path, data ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) } : {});
  } catch { throw Object.assign(new Error("offline"), { error: "offline" }); }
  const j = await r.json().catch(() => ({ error: "server" }));
  if (!r.ok) throw Object.assign(new Error(j.error || "server"), j, { status: r.status });
  return j;
}
const ERR = {
  phone: ["Enter a 10-digit Indian mobile number.", "10 இலக்க மொபைல் எண்ணை எழுதுங்கள்."],
  name: ["Enter your name, at least 2 letters.", "உங்கள் பெயரை எழுதுங்கள்."],
  password_short: ["Use at least 8 characters.", "குறைந்தது 8 எழுத்துகள் தேவை."],
  password_common: ["That password is too easy to guess. Choose another.", "இது எளிதில் ஊகிக்கக்கூடியது. வேறொன்று வையுங்கள்."],
  taken: ["This number already has an account. Log in instead.", "இந்த எண்ணில் ஏற்கனவே கணக்கு உள்ளது. உள்நுழையுங்கள்."],
  wrong: ["That number and password don't match.", "எண்ணும் கடவுச்சொல்லும் பொருந்தவில்லை."],
  wrong_code: ["That number and recovery code don't match.", "எண்ணும் மீட்புக் குறியீடும் பொருந்தவில்லை."],
  too_many: ["Too many tries. Wait 15 minutes and try again.", "அதிக முயற்சிகள். 15 நிமிடம் கழித்து முயலுங்கள்."],
  offline: ["Can't reach Anubhav. Check your connection and try again.", "இணைப்பு இல்லை. மீண்டும் முயலுங்கள்."],
  server: ["Something broke on our side. Try again.", "எங்கள் பக்கம் பிழை. மீண்டும் முயலுங்கள்."],
};

export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- app state
const Ctx = createContext(null);
export const useApp = () => useContext(Ctx);
export function AppProvider({ children }) {
  const [me, setMe] = useState(null);
  const [lang, setLangState] = useState(() => localStorage.getItem("lang") || "en");
  const [toast, setToast] = useState(null);
  const refresh = useCallback(async () => {
    const m = await api("/api/me").catch(() => ({ user: null, profile: {}, offline: true }));
    setMe(m);
    if (m.lang) { setLangState(m.lang); localStorage.setItem("lang", m.lang); }
    return m;
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  useEffect(() => { if (toast) { const i = setTimeout(() => setToast(null), 4500); return () => clearTimeout(i); } }, [toast]);
  const v = useMemo(() => {
    const t = (en, ta) => (lang === "ta" ? ta : en);
    return {
      me, refresh, lang, t, say: setToast,
      setLang: l => { setLangState(l); localStorage.setItem("lang", l); api("/api/profile", { lang: l }).catch(() => {}); },
      heard: l => { if (l && l !== lang) { setLangState(l); localStorage.setItem("lang", l); } },
      err: e => (ERR[e.error] ? t(...ERR[e.error]) : e.error || t(...ERR.server)),
    };
  }, [me, lang, refresh]);
  return <Ctx.Provider value={v}>{children}
    <div className="toasts" role="status"><AnimatePresence>{toast && <motion.div key={toast} className="toast" initial={{ y: 40, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 20, opacity: 0 }}><Check size={18} aria-hidden="true" />{toast}</motion.div>}</AnimatePresence></div>
  </Ctx.Provider>;
}

export const money = n => (n < 0 ? "−" : "") + "₹" + Math.abs(Math.round(n)).toLocaleString("en-IN");

// ---------- voice, through the browser's own speech service
export const canHear = () => !!(window.SpeechRecognition || window.webkitSpeechRecognition);
export function useMic(onText, long = false) {
  const { lang, t, say } = useApp();
  const [live, setLive] = useState(false);
  const rec = useRef(null), cb = useRef(onText);
  cb.current = onText;
  useEffect(() => () => rec.current && rec.current.abort(), []);
  const toggle = () => {
    if (rec.current) return rec.current.stop();
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!R) return say(t("Voice typing needs Chrome or Edge. You can type instead.", "குரலுக்கு Chrome அல்லது Edge தேவை. எழுதவும் செய்யலாம்."));
    window.speechSynthesis && speechSynthesis.cancel();
    const r = (rec.current = new R());
    r.lang = lang === "ta" ? "ta-IN" : "en-IN"; r.continuous = long;
    r.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) cb.current(e.results[i][0].transcript.trim()); };
    r.onerror = e => { if (e.error !== "aborted") say({ "not-allowed": t("Allow the microphone, then try again.", "மைக்கை அனுமதித்து மீண்டும் முயலுங்கள்."), "no-speech": t("I didn't hear anything. Try again.", "எதுவும் கேட்கவில்லை. மீண்டும் பேசுங்கள்.") }[e.error] || t("Voice typing didn't work. You can type instead.", "குரல் வேலை செய்யவில்லை. எழுதலாம்.")); };
    r.onend = () => { rec.current = null; setLive(false); };
    try { r.start(); setLive(true); } catch { rec.current = null; }
  };
  return [live, toggle];
}
export function speak(text, lang, onMissing) {
  if (!window.speechSynthesis) return;
  speechSynthesis.cancel();
  const vs = speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith(lang));
  if (!vs.length && lang === "ta") return onMissing();
  const u = new SpeechSynthesisUtterance(text.replace(/[•₹[\]]/g, " "));
  u.lang = lang === "ta" ? "ta-IN" : "en-IN";
  if (vs.length) u.voice = vs.find(v => v.lang.includes("IN")) || vs[0];
  speechSynthesis.speak(u);
}
// ---------- story records
export const CASH = ["capital", "rent_start", "rent_end", "price", "unit_cost"];
const FIELD = {
  sector: ["Business", "தொழில்"], area: ["Area", "பகுதி"], capital: ["Started with", "தொடங்கிய பணம்"], funding: ["Money from", "பணம் எங்கிருந்து"], rent_start: ["Rent", "வாடகை"], rent_end: ["Rent later", "பிறகு வாடகை"],
  price: ["Price of one", "ஒன்றின் விலை"], unit_cost: ["Cost of one", "ஒன்றின் செலவு"], orders_per_day: ["Sold a day", "ஒரு நாள் விற்பனை"], outcome: ["Now", "இப்போது"], months: ["Months run", "எத்தனை மாதம்"], reasons: ["What went wrong", "என்ன தவறானது"], lesson: ["Advice", "அறிவுரை"],
};
const VALUE = { running: ["still running", "நடக்கிறது"], closed: ["closed", "மூடியது"],   "wastage": ["Wastage", "உணவு வீணானது"], "rent rise": ["Rent rise", "வாடகை உயர்வு"], "competition": ["Competition", "அதிக போட்டி"], "credit given": ["Credit given", "கடன் கொடுத்து பணம் வராதது"], "costly borrowing": ["Costly borrowing", "அதிக வட்டிக் கடன்"], "late delivery": ["Late delivery", "தாமதமான டெலிவரி"], "input prices": ["Input prices", "பொருட்களின் விலை உயர்வு"], "health or family": ["Health or family", "உடல்நலம் அல்லது குடும்பம்"], "seasonal demand": ["Seasonal demand", "விடுமுறை கால விற்பனை குறைவு"] };
export const ordered = rec => Object.keys(FIELD).filter(k => rec[k]).map(k => [k, rec[k]]);
export const fieldName = (k, t) => t(...FIELD[k]);
export const BIZ = Object.fromEntries(catalog.businesses.map(b => [b.id, b]));
const cap = s => s.replace(/^./, c => c.toUpperCase());
export const word = (v, t) => (VALUE[v] ? t(...VALUE[v]) : BIZ[v] ? t(cap(BIZ[v].en), BIZ[v].ta) : v ? cap(String(v)) : v);
export const kindOf = v => BIZ[v]?.kind || "other";
export const show = (k, v, t) => (CASH.includes(k) ? money(v) : Array.isArray(v) ? v.map(x => word(x, t)).join(", ") : word(v, t));

const AREA_TA = { Salem: "சேலம்", "New Bus Stand": "புதிய பேருந்து நிலையம்", Fairlands: "ஃபேர்லேண்ட்ஸ்", Hasthampatti: "அஸ்தம்பட்டி", Ammapet: "அம்மாபேட்டை", Suramangalam: "சூரமங்கலம்", Gugai: "குகை", Shevapet: "செவ்வாய்ப்பேட்டை", Alagapuram: "அழகாபுரம்", Kondalampatti: "கொண்டலாம்பட்டி", Swarnapuri: "ஸ்வர்ணபுரி" };
export const town = (a, t) => t(a || "Salem", AREA_TA[a || "Salem"] || a);
export const SECTORS = catalog.businesses.map(b => b.id);
export const KINDS = { food: ["Food", "உணவு"], retail: ["Shops", "கடைகள்"], beauty: ["Beauty and fitness", "அழகு, உடற்பயிற்சி"], repair: ["Repair", "பழுதுபார்ப்பு"], service: ["Services", "சேவைகள்"], office: ["Office and events", "அலுவலகம், விழா"], teach: ["Teaching and care", "கற்பித்தல், பராமரிப்பு"], make: ["Making things", "தயாரிப்பு"], farm: ["Farming", "பண்ணை"] };
export const lessonOf = s => { const v = s.record.lesson?.value; return v ? v.replace(/^to /, "").replace(/^./, c => c.toUpperCase()) : ""; };
export const middle = a => { const s = a.filter(Boolean).sort((x, y) => x - y); return s.length ? (s[(s.length - 1) >> 1] + s[s.length >> 1]) / 2 : null; };
// How the stories for one business add up. Every number shown on the site about stories comes from here.
// Puts stories whose lesson is in the reader's language first
export const ownFirst = (list, lang) => { const own = s => s.record.lesson && /[\u0b80-\u0bff]/.test(lessonOf(s)) === (lang === "ta"); return [...list.filter(own), ...list.filter(s => !own(s))]; };
export function tally(list) {
  const running = list.filter(s => s.outcome === "running").length, why = {};
  list.filter(s => s.outcome === "closed").forEach(s => (s.record.reasons?.value || []).forEach(r => { why[r] = (why[r] || 0) + 1; }));
  const f = (...ks) => middle(list.flatMap(s => { const v = ks.map(k => s.record[k]?.value).find(Boolean); return v ? [v] : []; }));
  return { n: list.length, running, closed: list.length - running, why: Object.entries(why).sort((a, b) => b[1] - a[1]), price: f("price"), cost: f("unit_cost"), rent: f("rent_start"), orders: f("orders_per_day") };
}
export const DAYS = 26, TAKE_HOME = 10000; // the same rules the server uses
export const perDay = (price, cost, rent, home = 0) => (price > cost ? Math.ceil((rent + home) / (price - cost) / DAYS) : null);

// ---------- data
const useLoad = path => { const [d, set] = useState(null), [failed, setFailed] = useState(false); const load = useCallback(() => { setFailed(false); return api(path).then(set).catch(() => setFailed(true)); }, [path]); useEffect(() => { load(); }, [load]); return { d, load, failed }; };
let library = null; // stories are the same for everyone, so pages share one copy
export function useStories() {
  const [d, set] = useState(library), [failed, setFailed] = useState(false);
  const load = useCallback(() => { setFailed(false); return api("/api/stories").then(x => { library = x; set(x); }).catch(() => setFailed(true)); }, []);
  useEffect(() => { load(); }, [load]);
  return { d, load, failed };
}
export const useSummary = () => useLoad("/api/summary");
export const usePlaces = sector => useLoad("/api/places?sector=" + encodeURIComponent(sector));
export function useTitle(title) { useEffect(() => { document.title = title ? title + " · Anubhav" : "Anubhav"; }, [title]); }
