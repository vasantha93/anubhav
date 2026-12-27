import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, Check, Eye, EyeOff, KeyRound, LockKeyhole, Phone, UserRound } from "lucide-react";
import { api, useApp, useTitle } from "../core.jsx";
import { CopyButton } from "../components/bits.jsx";
import { LanguageSwitcher, Logo } from "../components/Layout.jsx";
import { Town } from "../components/Town.jsx";

const ICON = { name: UserRound, phone: Phone, code: KeyRound, password: LockKeyhole };
function Field({ label, hint, error, ok, reveal, ...p }) {
  const { t } = useApp();
  const [see, setSee] = useState(false), id = "f-" + p.name, I = ICON[p.name];
  return <div className={"field" + (error ? " bad" : ok ? " ok" : "")}><label htmlFor={id}>{label}</label><div><I className="fieldIcon" aria-hidden="true" /><input id={id} {...p} type={reveal ? (see ? "text" : "password") : p.type || "text"} aria-invalid={!!error} aria-describedby={id + "h"} />{ok && !error && !reveal && <Check className="tickOk" aria-hidden="true" />}{reveal && <button type="button" onClick={() => setSee(!see)} aria-pressed={see} aria-label={t("Show password", "கடவுச்சொல்லைக் காட்டு")}>{see ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}</button>}</div><small id={id + "h"}>{error || hint}</small></div>;
}
function Strength({ p }) {
  const { t } = useApp();
  const n = !p ? 0 : p.length < 8 || new Set(p).size < 4 ? 1 : p.length >= 12 && /\d/.test(p) && /[^\w]|[A-Z]/.test(p) ? 4 : p.length >= 10 || (/\d/.test(p) && /[a-z]/i.test(p)) ? 3 : 2;
  return <div className={"strength s" + n}><i /><i /><i /><i /><span aria-live="polite">{["", t("Too weak", "மிகவும் பலவீனம்"), t("Okay", "பரவாயில்லை"), t("Good", "நன்று"), t("Strong", "வலிமையானது")][n]}</span></div>;
}
// The left side: the street at dusk. Each box you fill in switches on another shop.
function NightStreet({ lit, mode, mine }) {
  const { t } = useApp(), up = i => ({ initial: { opacity: 0, y: 26 }, animate: { opacity: 1, y: 0 }, transition: { delay: 0.1 + i * 0.12, duration: 0.7, ease: [0.2, 0.75, 0.2, 1] } });
  const line = { login: t("Every new beginning deserves a little experience.", "ஒவ்வொரு புதிய தொடக்கத்துக்கும் கொஞ்சம் அனுபவம் தேவை."), signup: t("Open your shop with other people's lessons.", "மற்றவர்களின் பாடங்களுடன் உங்கள் கடையைத் திறங்கள்."), reset: t("Locked out? Your shop is still here.", "கடவுச்சொல் மறந்ததா? உங்கள் கடை இங்கேயே இருக்கிறது.") }[mode];
  return <aside className="authArt"><i className="moon" aria-hidden="true" /><motion.div {...up(0)}><Link to="/" className="brand" aria-label="Anubhav"><Logo light /></Link></motion.div>
    <div className="authSay"><motion.h2 {...up(1)}>{line}</motion.h2><motion.p {...up(2)}>{t("Your next business decision can start with the lessons of someone who has already been there.", "உங்கள் அடுத்த தொழில் முடிவு, ஏற்கனவே அந்த வழியில் சென்றவரின் பாடத்திலிருந்து தொடங்கலாம்.")}</motion.p></div>
    <motion.div className="authStreet" initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 1, ease: [0.2, 0.75, 0.2, 1] }}><Town night lit={lit} mine={mine} /></motion.div></aside>;
}
const phoneOk = p => /^(\+?91|0)?[6-9]\d{9}$/.test(p.replace(/[\s-]/g, ""));
export function AuthPage({ mode }) {
  const { t, err, refresh, me, lang } = useApp();
  const nav = useNavigate(), [q] = useSearchParams();
  const [f, setF] = useState({ name: "", phone: "", code: "", password: "" }), [msg, setMsg] = useState(null), [busy, setBusy] = useState(false), [code, setCode] = useState(null);
  const next = /^\/app(\/[a-z]*)?$/.test(q.get("next") || "") ? q.get("next") : "/app";
  useEffect(() => { setMsg(null); setF(x => ({ ...x, password: "", code: "" })); }, [mode]);
  const need = { login: ["phone", "password"], signup: ["name", "phone", "password"], reset: ["phone", "code", "password"] }[mode];
  const good = { name: f.name.trim().length > 1, phone: phoneOk(f.phone), code: f.code.replace(/[^a-z0-9]/gi, "").length === 12, password: f.password.length >= 8 };
  const where = { phone: "phone", name: "name", password_short: "password", password_common: "password", taken: "phone", wrong_code: "code" }[msg?.error];
  const e = k => (where === k ? err(msg) : null);
  const set = k => ({ name: k, value: f[k], ok: good[k], error: e(k), required: true, onChange: ev => { setF({ ...f, [k]: ev.target.value }); if (where === k || msg) setMsg(null); } });
  const submit = async ev => {
    ev.preventDefault(); setBusy(true); setMsg(null);
    try {
      const r = await api("/api/auth/" + mode, Object.fromEntries(need.map(k => [k, f[k]])));
      if (r.recovery) { setCode(r.recovery); api("/api/profile", { lang }).catch(() => {}); }
      await refresh(); if (!r.recovery) nav(next, { replace: true });
    } catch (x) { setMsg(x); }
    setBusy(false);
  };
  const title = { login: t("Welcome back.", "மீண்டும் வருக."), signup: t("Create your account", "கணக்கு தொடங்குங்கள்"), reset: t("Set a new password", "புதிய கடவுச்சொல்") }[mode];
  const sub = { login: t("Let's continue building your business journey.", "உங்கள் தொழில் பயணத்தைத் தொடர்வோம்."), signup: t("It's free. Your plan and accounts stay private.", "இலவசம். உங்கள் திட்டமும் கணக்கும் தனிப்பட்டவை."), reset: t("Use the recovery code you saved when you joined.", "சேரும்போது சேமித்த மீட்புக் குறியீட்டைப் பயன்படுத்துங்கள்.") }[mode];
  useTitle(title);
  return (
    <div className={"auth is-" + mode}><NightStreet mode={mode} mine={code ? "உங்கள் கடை" : null} lit={code ? 3 : 1 + Math.round((2 * need.filter(k => good[k]).length) / need.length)} />
      <main className="authForm"><header><LanguageSwitcher /></header><AnimatePresence mode="wait">
        {code ? <motion.div className="authCard" key="code" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
          <h1>{t("Save your recovery code", "மீட்புக் குறியீட்டைச் சேமியுங்கள்")}</h1><p>{t("If you forget your password, only this code can bring your account back. Write it down or take a photo. It is shown once.", "கடவுச்சொல் மறந்தால் இந்தக் குறியீடு மட்டுமே உதவும். எழுதி வையுங்கள். ஒருமுறை மட்டுமே காட்டப்படும்.")}</p>
          <output className="recovery">{code}</output><div className="cta"><CopyButton text={code}>{t("Copy code", "நகலெடு")}</CopyButton><button className="btn primary" onClick={() => nav(next, { replace: true })}>{t("I've saved it", "சேமித்துவிட்டேன்")}</button></div></motion.div>
          : <motion.form key={mode} className={"authCard" + (msg ? " shake" : "")} onSubmit={submit} noValidate initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -40 }} transition={{ duration: 0.25 }}>
            <h1>{title}</h1><p className="authSub">{sub}</p>
            {me?.user && !busy && <p className="already">{t(`This device is signed in as ${me.user.name}. That account stays safe.`, `இந்தச் சாதனத்தில் ${me.user.name} நுழைந்துள்ளார். அந்தக் கணக்கு பாதுகாப்பாக இருக்கும்.`)} <Link to="/app">{t("Open it", "திற")}</Link></p>}
            {mode === "signup" && <Field label={t("Your name", "உங்கள் பெயர்")} autoComplete="name" {...set("name")} />}
            <Field label={t("Mobile number", "மொபைல் எண்")} type="tel" inputMode="tel" autoComplete="username" hint={mode === "signup" ? t("Used only to log in. We keep a scrambled copy, not the number.", "உள்நுழைய மட்டும். எண்ணை அப்படியே சேமிப்பதில்லை.") : ""} {...set("phone")} />
            {mode === "reset" && <Field label={t("Recovery code", "மீட்புக் குறியீடு")} autoComplete="off" placeholder="XXXX-XXXX-XXXX" {...set("code")} />}
            <Field label={mode === "reset" ? t("New password", "புதிய கடவுச்சொல்") : t("Password", "கடவுச்சொல்")} reveal autoComplete={mode === "login" ? "current-password" : "new-password"} hint={mode === "login" ? "" : t("At least 8 characters", "குறைந்தது 8 எழுத்துகள்")} {...set("password")} />
            {mode === "login" && <Link className="forgot" to="/reset">{t("Forgot password?", "கடவுச்சொல் மறந்ததா?")}</Link>}
            {mode !== "login" && <Strength p={f.password} />}
            {msg && !where && <p className="formError" role="alert">{err(msg)}</p>}
            <button className="btn hot big full" disabled={busy}>{busy ? t("One moment…", "ஒரு நிமிடம்…") : { login: t("Log in", "உள்நுழை"), signup: t("Create account", "கணக்கு தொடங்கு"), reset: t("Save new password", "கடவுச்சொல்லைச் சேமி") }[mode]}{!busy && <ArrowRight className="go" size={20} aria-hidden="true" />}</button>
            <p className="stay">{t("You stay logged in on this device for 30 days, or until you log out.", "இந்தச் சாதனத்தில் 30 நாட்கள், அல்லது வெளியேறும் வரை நுழைந்தே இருப்பீர்கள்.")}</p>
            <div className="swap"><p>{mode === "login" ? <>{t("New here?", "புதியவரா?")} <Link to="/signup">{t("Create an account", "கணக்கு தொடங்கு")}</Link></> : <>{t("Already joined?", "ஏற்கனவே சேர்ந்தவரா?")} <Link to="/login">{t("Log in", "உள்நுழை")}</Link></>}</p><Link className="guest" to="/app/talk">{t("Continue as a guest", "விருந்தினராகத் தொடர")}</Link></div>
          </motion.form>}</AnimatePresence></main></div>
  );
}
