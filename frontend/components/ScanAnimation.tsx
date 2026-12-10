"use client";

import { motion } from "framer-motion";
import { Check, Loader2, Sparkles } from "lucide-react";
import type { VisionAnalysis } from "@/lib/types";

interface ScanAnimationProps {
  scanning: boolean;
  analysis: VisionAnalysis | null;
}

const CHECKLIST = [
  "Category detected",
  "Colour detected",
  "Brand/OCR extracted",
  "Distinctive clues found",
  "Item DNA created",
];

export default function ScanAnimation({ scanning, analysis }: ScanAnimationProps) {
  if (!scanning && !analysis) return null;

  return (
    <section
      aria-label="Gemini Vision Detective analysis"
      aria-live="polite"
      role="status"
      className="glass-card rounded-3xl border-indigo-400/30 bg-gradient-to-br from-indigo-500/15 via-slate-900/40 to-amber-500/10 p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-indigo-600 text-white shadow-[0_0_18px_rgba(99,102,241,0.45)]">
            {scanning ? (
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
            ) : (
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            )}
          </span>
          <div>
            <p className="text-sm font-bold text-white">
              {scanning
                ? "Gemini Vision Detective is analysing..."
                : "Gemini Vision Detective extracted Item DNA"}
            </p>
            <p className="text-xs text-slate-300">
              {analysis?.cached
                ? "Served instantly from Gemini analysis cache"
                : `Model: ${analysis?.source || "gemini-1.5-flash"}`}
            </p>
          </div>
        </div>

        {analysis && (
          <span className="rounded-full border border-emerald-400/35 bg-emerald-500/20 px-3 py-1 text-xs font-bold text-emerald-200">
            {Math.round((analysis.confidence || 0.9) * 100)}% Confidence
          </span>
        )}
      </div>

      <ul className="mt-4 grid gap-2 sm:grid-cols-2">
        {CHECKLIST.map((step, index) => {
          const done = Boolean(analysis) && !scanning;
          return (
            <motion.li
              key={step}
              initial={{ opacity: 0.4, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.08 }}
              className="glass-subcard flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-slate-100"
            >
              {done ? (
                <Check className="h-4 w-4 text-emerald-400" aria-hidden="true" />
              ) : (
                <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-300" aria-hidden="true" />
              )}
              <span>{step}</span>
            </motion.li>
          );
        })}
      </ul>

      {analysis && !scanning && (
        <div className="mt-4 rounded-2xl border border-white/15 bg-slate-950/75 p-4 font-mono text-xs text-slate-100 backdrop-blur-md">
          <div className="mb-1.5 flex items-center justify-between text-[11px] uppercase tracking-wider text-indigo-300">
            <span>Structured Item DNA JSON</span>
            <span>Gemini Vision Service</span>
          </div>
          <pre className="overflow-x-auto whitespace-pre-wrap text-slate-200">
            {JSON.stringify(
              {
                category: analysis.category,
                colour: analysis.colour,
                brand: analysis.brand,
                ocr_text: analysis.ocr_text,
                distinctive_features: analysis.distinctive_features,
                confidence: analysis.confidence,
              },
              null,
              2
            )}
          </pre>
        </div>
      )}
    </section>
  );
}
