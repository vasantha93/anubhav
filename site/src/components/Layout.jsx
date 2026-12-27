// The frames around the pages: a public top bar, and a sidebar once someone has signed in.
import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";
import { ArrowRight, BookOpenText, ChevronsUpDown, CircleHelp, HandHeart, Home, LogIn, LogOut, MapPinned, Menu, MessageCircle, NotebookPen, Settings2, ShieldCheck, UserPlus, X } from "lucide-react";
import { api, useApp } from "../core.jsx";
import { Mark } from "./Mark.jsx";

const NAV = [["/app", Home, "Home", "முகப்பு"], ["/app/talk", MessageCircle, "Talk", "பேசு"], ["/app/places", MapPinned, "Places", "இடங்கள்"], ["/app/stories", BookOpenText, "Stories", "அனுபவங்கள்"], ["/app/share", HandHeart, "Share a story", "அனுபவம் பகிர்"], ["/app/accounts", NotebookPen, "Accounts", "கணக்கு"]];
const PARTS = [["about", "About", "எங்களைப் பற்றி"], ["how", "How it works", "எப்படி இயங்குகிறது"], ["stories", "Stories", "அனுபவங்கள்"]];

export const Logo = ({ light }) => { const { t } = useApp(); return <span className={"logo" + (light ? " light" : "")}><Mark light={light} /><b>{t("Anubhav", "அனுபவ்")}</b></span>; };

export function LanguageSwitcher() {
  const { lang, setLang } = useApp();
  return <div className="lang" role="group" aria-label="Language / மொழி">{[["ta", "தமிழ்"], ["en", "English"]].map(([k, l]) => <button type="button" key={k} lang={k} aria-pressed={lang === k} onClick={() => setLang(k)}><span>{l}</span></button>)}<i className={lang} aria-hidden="true" /></div>;
}

function useOutside(open, close) {
  const box = useRef(null);
  useEffect(() => {
    if (!open) return;
    const off = e => { if (e.key === "Escape" || (e.type === "pointerdown" && !box.current?.contains(e.target))) close(); };
    addEventListener("pointerdown", off); addEventListener("keydown", off);
    return () => { removeEventListener("pointerdown", off); removeEventListener("keydown", off); };
  }, [open]);
  return box;
}
function AccountLinks() {
  const { t, me, refresh, say, err } = useApp(), nav = useNavigate();
  const out = async () => { try { await api("/api/auth/logout", {}); nav("/"); await refresh(); say(t("You're logged out", "வெளியேறிவிட்டீர்கள்")); } catch (e) { say(err(e)); } };
  return <>{me?.user ? <><Link to="/app/profile"><Settings2 aria-hidden="true" />{t("Profile and password", "சுயவிவரம், கடவுச்சொல்")}</Link><Link to="/signup"><UserPlus aria-hidden="true" />{t("Create a new account", "புதிய கணக்கு தொடங்கு")}</Link><Link to="/login"><LogIn aria-hidden="true" />{t("Use another account", "வேறு கணக்கில் நுழை")}</Link></>
    : <><Link to="/signup"><UserPlus aria-hidden="true" />{t("Create account", "கணக்கு தொடங்கு")}</Link><Link to="/login"><LogIn aria-hidden="true" />{t("Log in", "உள்நுழை")}</Link><Link to="/app/profile"><Settings2 aria-hidden="true" />{t("My business details", "என் தொழில் விவரம்")}</Link></>}
    {me?.team && <Link to="/app/team"><ShieldCheck aria-hidden="true" />{t("Team desk", "குழு")}</Link>}<Link to="/help"><CircleHelp aria-hidden="true" />{t("Help", "உதவி")}</Link>
    {me?.user && <button type="button" onClick={out}><LogOut aria-hidden="true" />{t("Log out", "வெளியேறு")}</button>}</>;
}
function UserSection() {
  const { t, me } = useApp(), [open, setOpen] = useState(false), { key } = useLocation(), box = useOutside(open, () => setOpen(false)), u = me?.user;
  useEffect(() => setOpen(false), [key]);
  return <div className="userBox" ref={box}><AnimatePresence>{open && <motion.div className="menu" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }} transition={{ duration: 0.15 }}><AccountLinks /></motion.div>}</AnimatePresence>
    <button type="button" className="userBtn" aria-expanded={open} onClick={() => setOpen(!open)}><i aria-hidden="true">{u ? [...u.name][0].toUpperCase() : <UserPlus size={18} />}</i><span><b>{u ? u.name : t("Guest", "விருந்தினர்")}</b><small>{u ? me.profile?.shop || t("Your account", "உங்கள் கணக்கு") : t("Log in or join", "உள்நுழை அல்லது சேர")}</small></span><ChevronsUpDown size={17} aria-hidden="true" /></button></div>;
}
// Menus that drop down on small screens
function Drop({ children, label }) {
  const { t } = useApp(), [open, setOpen] = useState(false), { key, hash } = useLocation(), box = useOutside(open, () => setOpen(false));
  useEffect(() => setOpen(false), [key, hash]);
  return <div className="drop" ref={box}><button type="button" className="iconBtn" aria-expanded={open} aria-label={label || t("Menu", "பட்டியல்")} onClick={() => setOpen(!open)}>{open ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}</button>
    <AnimatePresence>{open && <motion.div className="menu" onClick={e => e.target.closest("a") && setOpen(false)} initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.15 }}>{children}</motion.div>}</AnimatePresence></div>;
}

/** The bar on the front page. With `app`, a guest's bar on the other pages. */
export function PublicNav({ app }) {
  const { t, me } = useApp(), { pathname } = useLocation(), [down, setDown] = useState(false);
  useEffect(() => { const f = () => setDown(scrollY > 12); f(); addEventListener("scroll", f, { passive: true }); return () => removeEventListener("scroll", f); }, []);
  const list = app ? NAV.slice(1).map(([to, , en, ta]) => <Link key={to} to={to} aria-current={pathname === to ? "page" : undefined}>{t(en, ta)}</Link>) : PARTS.map(([id, en, ta]) => <a key={id} href={"#" + id}>{t(en, ta)}</a>);
  const go = me?.user ? <Link className="btn primary" to="/app">{t("Go to dashboard", "முகப்புக்குச் செல்")}<ArrowRight className="go" size={18} aria-hidden="true" /></Link> : <><Link className="login" to="/login">{t("Login", "உள்நுழை")}</Link><Link className="btn primary" to="/signup">{t("Get Started", "தொடங்குங்கள்")}</Link></>;
  return <header className={"pubNav" + (down ? " down" : "")}><Link to="/" className="brand"><Logo /></Link><nav aria-label={t("Main", "முதன்மை")}>{list}</nav><LanguageSwitcher /><div className="navGo">{go}</div>
    <Drop>{list}<hr />{me?.user ? <Link to="/app">{t("Go to dashboard", "முகப்புக்குச் செல்")}</Link> : <><Link to="/login">{t("Login", "உள்நுழை")}</Link><Link to="/signup">{t("Create account", "கணக்கு தொடங்கு")}</Link></>}<Link to="/help">{t("Help", "உதவி")}</Link></Drop></header>;
}
export function Sidebar() {
  const { t } = useApp(), { pathname } = useLocation();
  return <aside className="side"><Link to="/" className="brand"><Logo light /></Link>
    <nav aria-label={t("Main", "முதன்மை")}>{NAV.map(([to, I, en, ta]) => <Link key={to} to={to} title={t(en, ta)} aria-current={to === pathname ? "page" : undefined}>{to === pathname && <motion.i layoutId="here" transition={{ type: "spring", stiffness: 420, damping: 36 }} />}<I aria-hidden="true" /><span>{t(en, ta)}</span></Link>)}</nav>
    <LanguageSwitcher /><UserSection /></aside>;
}
export function MobileHeader() {
  const { t } = useApp();
  return <header className="topbar"><Link to="/" className="brand"><Logo /></Link><LanguageSwitcher /><Drop><Link to="/app/share"><HandHeart aria-hidden="true" />{t("Share a story", "அனுபவம் பகிர்")}</Link><AccountLinks /></Drop></header>;
}
export function MobileNavigation({ guest }) {
  const { t } = useApp(), { pathname } = useLocation();
  return <nav className="bottomNav" aria-label={t("Main", "முதன்மை")}>{[0, 2, 1, 3, 5].map(n => { const [to, I, en, ta] = NAV[n]; return <Link key={to} to={guest && !n ? "/" : to} aria-current={to === pathname ? "page" : undefined} className={n === 1 ? "mid" : ""}><span className="ic"><I aria-hidden="true" /></span>{n === 3 ? t("Stories", "அனுபவம்") : t(en, ta)}</Link>; })}</nav>;
}
export function Footer() {
  const { t } = useApp();
  return <footer className="foot"><div><Logo light /><p>{t("Business advice for first-time founders in Salem, from people who already tried.", "சேலத்தில் முதல்முறை தொழில் தொடங்குவோருக்கு, ஏற்கனவே முயன்றவர்களின் அறிவுரை.")}</p></div>
    <nav aria-label={t("Explore", "பாருங்கள்")}><Link to="/app/talk">{t("Talk to Anubhav", "அனுபவுடன் பேசு")}</Link><Link to="/app/places">{t("Places", "இடங்கள்")}</Link><Link to="/app/stories">{t("Stories", "அனுபவங்கள்")}</Link><Link to="/app/share">{t("Share a story", "அனுபவம் பகிர்")}</Link></nav>
    <nav aria-label={t("More", "மேலும்")}><Link to="/how">{t("How it decides", "எப்படி முடிவெடுக்கிறது")}</Link><Link to="/help">{t("Help", "உதவி")}</Link><Link to="/privacy">{t("Privacy", "தனியுரிமை")}</Link><Link to="/signup">{t("Create account", "கணக்கு தொடங்கு")}</Link></nav>
    <LanguageSwitcher />
    <p className="fine">{t("A student prototype for Salem, Tamil Nadu. The sample stories are invented for testing. Map data © OpenStreetMap contributors.", "சேலத்துக்கான மாணவர் மாதிரி. மாதிரி அனுபவங்கள் சோதனைக்காக உருவாக்கப்பட்டவை. வரைபடத் தரவு © OpenStreetMap பங்களிப்பாளர்கள்.")}</p></footer>;
}
