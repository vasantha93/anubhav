import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, money, town, useApp, useTitle, word } from "../core.jsx";
import { Loading, PageHead } from "../components/bits.jsx";
import { ShopFront } from "../components/Town.jsx";

export function Profile() {
  const { t, me, refresh, say, err } = useApp();
  const nav = useNavigate();
  const [name, setName] = useState(null), [shop, setShop] = useState(null), [pw, setPw] = useState({ old: "", new: "" }), [del, setDel] = useState(null), [msg, setMsg] = useState({});
  useTitle(t("Profile", "சுயவிவரம்"));
  if (!me) return <Loading />;
  const run = (k, fn) => async e => { e?.preventDefault(); setMsg({}); try { await fn(); } catch (x) { setMsg({ [k]: err(x) }); } };
  const p = me.profile || {}, u = me.user;
  const Err = ({ k }) => <p role="alert" className={msg[k] ? "formError" : ""}>{msg[k]}</p>;
  return <><PageHead tone="sage" art={<ShopFront sign={p.shop || t("Your shop", "உங்கள் கடை")} kind={p.sector} open={!!me.joined} />} title={u ? u.name : t("Your business details", "உங்கள் தொழில் விவரம்")}><p>{me.joined ? t("Your shop is open. Keep its details up to date here.", "உங்கள் கடை திறந்திருக்கிறது. விவரங்களை இங்கே மாற்றலாம்.") : t("Answer a few questions in Talk and your shop opens.", "பேசும் பக்கத்தில் சில கேள்விகளுக்குப் பதில் சொன்னால் கடை திறக்கும்.")}</p></PageHead><div className="profileGrid">
    <form className="panel" onSubmit={run("a", async () => { await api("/api/profile", { ...(u ? { name: name ?? u.name } : {}), shop: shop ?? p.shop ?? "" }); await refresh(); say(t("Saved", "சேமிக்கப்பட்டது")); })}><h2>{t("You and your business", "நீங்களும் உங்கள் தொழிலும்")}</h2>
      {u && <><label htmlFor="pn">{t("Name", "பெயர்")}</label><input id="pn" value={name ?? u.name} maxLength={60} onChange={e => setName(e.target.value)} /><p>{t("Mobile number ending", "மொபைல் எண் முடிவு")} {u.tail}</p></>}
      <label htmlFor="ps">{t("Shop name", "கடையின் பெயர்")}</label><input id="ps" value={shop ?? p.shop ?? ""} maxLength={40} onChange={e => setShop(e.target.value)} />
      <dl><div><dt>{t("Business", "தொழில்")}</dt><dd>{p.sector ? word(p.sector, t) : "–"}</dd></div><div><dt>{t("Area", "பகுதி")}</dt><dd>{p.home ? t("From home", "வீட்டிலிருந்து") : (p.area ? town(p.area, t) : "–")}</dd></div><div><dt>{t("Savings", "சேமிப்பு")}</dt><dd>{p.savings != null ? money(p.savings) : "–"}</dd></div></dl><button className="btn primary">{t("Save", "சேமி")}</button><Err k="a" /></form>
    {u ? <><form className="panel" onSubmit={run("p", async () => { await api("/api/auth/password", pw); setPw({ old: "", new: "" }); say(t("Password changed. Other devices are logged out.", "கடவுச்சொல் மாறியது. மற்றச் சாதனங்கள் வெளியேறின.")); })}><h2>{t("Change password", "கடவுச்சொல் மாற்று")}</h2>
      <label htmlFor="po">{t("Current password", "இப்போதைய கடவுச்சொல்")}</label><input id="po" type="password" autoComplete="current-password" value={pw.old} onChange={e => setPw({ ...pw, old: e.target.value })} /><label htmlFor="pw">{t("New password", "புதிய கடவுச்சொல்")}</label><input id="pw" type="password" autoComplete="new-password" value={pw.new} onChange={e => setPw({ ...pw, new: e.target.value })} /><button className="btn line" disabled={!pw.old || !pw.new}>{t("Change password", "கடவுச்சொல் மாற்று")}</button><Err k="p" /></form>
      <section className="panel"><h2>{t("Leave", "வெளியேறு")}</h2><button className="btn line" onClick={run("l", async () => { await api("/api/auth/logout", {}); await refresh(); nav("/"); })}>{t("Log out", "வெளியேறு")}</button><Err k="l" />
        {del == null ? <button className="link danger" onClick={() => setDel("")}>{t("Delete my account", "என் கணக்கை அழி")}</button> : <form onSubmit={run("d", async () => { await api("/api/auth/delete", { password: del }); await refresh(); say(t("Your account is deleted.", "கணக்கு அழிக்கப்பட்டது.")); nav("/"); })}><p>{t("This erases your accounts and chat. It cannot be undone. Enter your password to confirm.", "உங்கள் கணக்கும் உரையாடலும் அழியும். மீட்க முடியாது. உறுதி செய்ய கடவுச்சொல்லை இடுங்கள்.")}</p><input type="password" autoComplete="current-password" aria-label={t("Password", "கடவுச்சொல்")} value={del} onChange={e => setDel(e.target.value)} /><div className="cta"><button className="btn primary" disabled={!del}>{t("Delete for good", "நிரந்தரமாக அழி")}</button><button type="button" className="btn line" onClick={() => setDel(null)}>{t("Keep it", "வேண்டாம்")}</button></div><Err k="d" /></form>}</section></>
      : <section className="panel"><h2>{t("Keep your work", "உங்கள் வேலையைச் சேமியுங்கள்")}</h2><p>{t("Create an account and everything you've done as a guest comes with you.", "கணக்கு தொடங்கினால் இதுவரை செய்தவை அனைத்தும் அதில் சேரும்.")}</p><div className="cta"><Link className="btn primary" to="/signup">{t("Create account", "கணக்கு தொடங்கு")}</Link><Link className="btn line" to="/login">{t("Log in", "உள்நுழை")}</Link></div></section>}</div></>;
}

