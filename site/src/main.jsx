import { lazy, Suspense, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation, useParams } from "react-router-dom";
import { MotionConfig, motion } from "motion/react";
import "@fontsource-variable/manrope/index.css";
import "@fontsource-variable/inter/index.css";
import "@fontsource-variable/noto-sans-tamil/index.css";
import "./styles/base.css";
import "./styles/layout.css";
import "./styles/pages.css";
import "./styles/app.css";
import "./styles/landing.css";
import "./styles/auth.css";
import "./styles/calm.css"; // the current look, last so it wins
import { AppProvider, useApp } from "./core.jsx";
import { Loading } from "./components/bits.jsx";
import { Cursor } from "./components/Cursor.jsx";
import { Footer, MobileHeader, MobileNavigation, PublicNav, Sidebar } from "./components/Layout.jsx";
import { AuthPage } from "./pages/Auth.jsx";
import { DocPage, Missing } from "./pages/Docs.jsx";
import { Home } from "./pages/Home.jsx";
import { Landing } from "./pages/Landing.jsx";

const page = (load, name) => lazy(() => load().then(m => ({ default: m[name] })));
const PAGES = { talk: page(() => import("./pages/Talk.jsx"), "Talk"), places: page(() => import("./pages/Places.jsx"), "Places"), stories: page(() => import("./pages/Stories.jsx"), "Stories"), share: page(() => import("./pages/Share.jsx"), "Share"),
  accounts: page(() => import("./pages/Accounts.jsx"), "Accounts"), profile: page(() => import("./pages/Profile.jsx"), "Profile"), team: page(() => import("./pages/Team.jsx"), "Team") };

function Top() {
  const { pathname } = useLocation();
  useEffect(() => { scrollTo({ top: 0, behavior: "instant" }); }, [pathname]);
  return null;
}
// Signed-in people get the sidebar. Guests may still use every tool, under the public top bar.
function Shell() {
  const { me, t } = useApp(), { pathname } = useLocation(), part = pathname === "/app" ? "home" : pathname.split("/").pop(), guest = !me?.user;
  if (!me) return <Loading />;
  if (guest && part === "home") return <Navigate to="/login" replace />;
  return <div className={"shell on-" + part + (guest ? " guest" : "")}><a className="skip" href="#main">{t("Skip to content", "உள்ளடக்கத்துக்குச் செல்")}</a>{guest ? <PublicNav app /> : <><Sidebar /><MobileHeader /></>}
    <main id="main" tabIndex={-1}><motion.div key={part} className="pageIn" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}><Suspense fallback={<Loading />}><Outlet /></Suspense></motion.div>{guest && part !== "talk" && <Footer />}</main><MobileNavigation guest={guest} /></div>;
}
function AppPart() { const { part } = useParams(), P = PAGES[part]; return P ? <P /> : <Navigate to="/app" replace />; }

createRoot(document.getElementById("root")).render(
  <MotionConfig reducedMotion="user"><AppProvider><BrowserRouter><Top /><Cursor /><Routes>
    {["login", "signup", "reset"].map(m => <Route key={m} path={"/" + m} element={<AuthPage mode={m} />} />)}
    <Route path="/" element={<Landing />} /><Route element={<Shell />}><Route path="/app" element={<Home />} /><Route path="/app/:part" element={<AppPart />} />
      {["how", "privacy", "help"].map(m => <Route key={m} path={"/" + m} element={<DocPage id={m} />} />)}<Route path="*" element={<Missing />} /></Route>
  </Routes></BrowserRouter></AppProvider></MotionConfig>);
