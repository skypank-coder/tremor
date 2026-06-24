"use client";

import { useEffect, useState } from "react";
import type { RiskScore } from "../lib/types";

const BAND_COLOR: Record<string, string> = {
  low: "#34d399",
  moderate: "#f59e0b",
  high: "#fb923c",
  critical: "#ef4444",
};

export default function RiskGauge({ risk }: { risk: RiskScore }) {
  const [shown, setShown] = useState(0);
  const color = BAND_COLOR[risk.band] ?? "#22d3ee";

  useEffect(() => {
    const reduce =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      setShown(risk.score);
      return;
    }
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const p = Math.min(1, (now - start) / 1000);
      const eased = 1 - Math.pow(1 - p, 3);
      setShown(Math.round(risk.score * eased));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [risk.score]);

  const R = 52;
  const C = 2 * Math.PI * R;
  const sweep = 0.75; // 270° arc
  const arc = C * sweep;
  const filled = arc * (shown / 100);

  return (
    <div className="gauge-wrap">
      <svg viewBox="0 0 140 140" className="gauge-svg">
        <circle
          cx="70"
          cy="70"
          r={R}
          fill="none"
          stroke="rgba(255,255,255,0.07)"
          strokeWidth="10"
          strokeDasharray={`${arc} ${C}`}
          strokeLinecap="round"
          transform="rotate(135 70 70)"
        />
        <circle
          cx="70"
          cy="70"
          r={R}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeDasharray={`${filled} ${C}`}
          strokeLinecap="round"
          transform="rotate(135 70 70)"
          style={{ filter: `drop-shadow(0 0 6px ${color})`, transition: "stroke 0.3s" }}
        />
      </svg>
      <div className="gauge-center">
        <div className="gauge-score" style={{ color }}>
          {shown}
        </div>
        <div className="gauge-band" style={{ color }}>
          {risk.band}
        </div>
        <div className="gauge-conf">conf {(risk.confidence * 100).toFixed(0)}%</div>
      </div>
    </div>
  );
}
