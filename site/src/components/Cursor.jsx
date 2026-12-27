// A soft ring that follows the mouse and opens over anything you can press.
// The normal pointer stays, and touch screens and reduced-motion users never see the ring.
import { useEffect, useState } from "react";
import { motion, useMotionValue, useSpring } from "motion/react";
import { calm } from "../core.jsx";

export function Cursor() {
  const [on] = useState(() => matchMedia("(hover: hover) and (pointer: fine)").matches && !calm()), [state, setState] = useState("off");
  const x = useMotionValue(-80), y = useMotionValue(-80), sx = useSpring(x, { stiffness: 420, damping: 34, mass: 0.6 }), sy = useSpring(y, { stiffness: 420, damping: 34, mass: 0.6 });
  useEffect(() => {
    if (!on) return;
    const move = e => {
      if (e.pointerType !== "mouse") return;
      x.set(e.clientX); y.set(e.clientY);
      const el = e.target.closest?.("a,button,summary,label,select,input,textarea");
      setState(!el ? "idle" : el.matches("input:not([type=range]):not([type=checkbox]),textarea") ? "off" : el.disabled ? "idle" : "over");
    };
    const down = () => setState(s => (s === "over" ? "press" : s)), up = () => setState(s => (s === "press" ? "over" : s)), out = e => { if (!e.relatedTarget) setState("off"); };
    addEventListener("pointermove", move, { passive: true }); addEventListener("pointerdown", down); addEventListener("pointerup", up); document.addEventListener("pointerout", out);
    return () => { removeEventListener("pointermove", move); removeEventListener("pointerdown", down); removeEventListener("pointerup", up); document.removeEventListener("pointerout", out); };
  }, [on]);
  return on ? <motion.div className={"cursor " + state} style={{ x: sx, y: sy }} aria-hidden="true"><i /></motion.div> : null;
}
