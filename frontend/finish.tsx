import { useEffect } from "react";

// Fine-line engraving shared by the public artwork and workspace.
export function Contours() {
  return (
    <svg
      className="contours"
      aria-hidden="true"
      viewBox="0 0 800 420"
      preserveAspectRatio="none"
      fill="none"
      stroke="currentColor"
      strokeWidth=".85"
    >
      {Array.from({ length: 48 }, (_, i) => (
        <path
          key={i}
          d={`M-10 ${286 + i * 3} C240 ${-60 + i * 12} 410 ${600 - i * 9} 810 ${12 + i * 4}`}
        />
      ))}
    </svg>
  );
}

export function Reflections() {
  useEffect(() => {
    const media = matchMedia(
      "(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)",
    );
    let current: HTMLElement | null = null,
      frame = 0;
    function clear() {
      cancelAnimationFrame(frame);
      current?.style.removeProperty("--reflection");
      current = null;
    }
    function move(e: PointerEvent) {
      const next =
        e.pointerType === "mouse" && e.target instanceof Element
          ? e.target.closest<HTMLElement>(
              ".bank,.balance-plan,.features .panel,.tool-grid article,.spend-preview,.welcome-art,.snapshot,.vault article",
            )
          : null;
      if (next !== current) clear();
      if (!next) return;
      current = next;
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const box = next.getBoundingClientRect();
        next.style.setProperty(
          "--reflection",
          `radial-gradient(230px circle at ${e.clientX - box.left}px ${e.clientY - box.top}px,rgba(63,237,164,.12),transparent)`,
        );
      });
    }
    function sync() {
      document.documentElement.toggleAttribute("data-paused", document.hidden);
      clear();
      document.removeEventListener("pointermove", move);
      if (!document.hidden && media.matches)
        document.addEventListener("pointermove", move, { passive: true });
    }
    sync();
    media.addEventListener("change", sync);
    document.addEventListener("visibilitychange", sync);
    document.addEventListener("pointerleave", clear);
    return () => {
      clear();
      document.documentElement.removeAttribute("data-paused");
      media.removeEventListener("change", sync);
      document.removeEventListener("visibilitychange", sync);
      document.removeEventListener("pointerleave", clear);
      document.removeEventListener("pointermove", move);
    };
  }, []);
  return null;
}
