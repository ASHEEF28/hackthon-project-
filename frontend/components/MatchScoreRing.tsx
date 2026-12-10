"use client";

import { motion } from "framer-motion";

interface MatchScoreRingProps {
  score: number;
  label?: string;
}

export default function MatchScoreRing({ score, label }: MatchScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, Math.round(score)));
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    clamped >= 85 ? "#34D399" : clamped >= 70 ? "#FBBF24" : "#94A3B8";

  return (
    <div className="flex items-center gap-4">
      <div className="relative h-28 w-28 shrink-0 rounded-full bg-white/[0.04] p-1 shadow-[inset_0_1px_0_rgba(255,255,255,0.18)]">
        <svg viewBox="0 0 108 108" className="h-full w-full -rotate-90 drop-shadow-[0_0_12px_rgba(52,211,153,0.35)]" aria-hidden="true">
          <circle
            cx="54"
            cy="54"
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.12)"
            strokeWidth="10"
          />
          <motion.circle
            cx="54"
            cy="54"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 0.9, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-extrabold text-white">{clamped}%</span>
          <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-300">
            Match
          </span>
        </div>
      </div>

      <div>
        <span
          className={`inline-block rounded-full border px-3 py-1 text-xs font-bold backdrop-blur-md ${
            clamped >= 85
              ? "border-emerald-400/35 bg-emerald-500/20 text-emerald-200"
              : clamped >= 70
              ? "border-amber-400/35 bg-amber-500/20 text-amber-200"
              : "border-white/15 bg-white/10 text-slate-200"
          }`}
        >
          {label || (clamped >= 85 ? "Strong Match" : "Possible Match")}
        </span>
        <p className="mt-1.5 text-sm text-slate-300">
          Weighted multi-agent visual, text, spatial, and temporal confidence.
        </p>
      </div>
    </div>
  );
}
