"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { CheckCircle2, Lock, ShieldAlert, ShieldCheck } from "lucide-react";
import type { VerificationQuestion, VerificationResult } from "@/lib/types";

interface VerificationQuizProps {
  questions: VerificationQuestion[];
  requiredScore: number;
  attempts: number;
  submitting: boolean;
  result: VerificationResult | null;
  error?: string | null;
  onSubmit: (answers: Array<{ index: number; answer: string }>) => Promise<void>;
}

export default function VerificationQuiz({
  questions,
  requiredScore,
  attempts,
  submitting,
  result,
  error,
  onSubmit,
}: VerificationQuizProps) {
  const [answers, setAnswers] = useState<Record<number, string>>({});

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const payload = questions.map((q) => ({
      index: q.index,
      answer: (answers[q.index] || "").trim(),
    }));
    await onSubmit(payload);
  };

  return (
    <section
      aria-label="Ownership Guardian verification quiz"
      className="glass-panel rounded-3xl p-6"
    >
      <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-indigo-300">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            Ownership Guardian Agent
          </p>
          <h2 className="mt-1 text-2xl font-bold text-white">
            Prove ownership using private details
          </h2>
          <p className="mt-1 text-sm text-slate-300">
            Answer at least {requiredScore} of {questions.length} hidden-clue questions accurately to unlock your one-time QR handover pass.
          </p>
        </div>

        <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-semibold text-slate-200 backdrop-blur-md">
          Attempts: {result?.attempts ?? attempts} / 5
        </span>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        <fieldset className="space-y-4">
          <legend className="sr-only">Ownership verification questions</legend>
          {questions.map((q) => {
            const inputId = `verification-question-${q.index}`;
            return (
              <div
                key={q.index}
                className="glass-subcard rounded-2xl p-4"
              >
                <label
                  htmlFor={inputId}
                  className="block text-sm font-bold text-white"
                >
                  Question {q.index + 1}: {q.question}
                </label>
                {q.hint && (
                  <p className="mt-0.5 text-xs text-slate-400">{q.hint}</p>
                )}
                <input
                  id={inputId}
                  name={inputId}
                  type="text"
                  required
                  value={answers[q.index] || ""}
                  onChange={(e) =>
                    setAnswers((prev) => ({ ...prev, [q.index]: e.target.value }))
                  }
                  placeholder="Type your answer..."
                  className="glass-input mt-2.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
                />
              </div>
            );
          })}
        </fieldset>

        {error && (
          <div
            role="alert"
            className="flex items-center gap-2 rounded-2xl border border-red-400/35 bg-red-500/15 p-3.5 text-sm font-medium text-red-200 backdrop-blur-md"
          >
            <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <div
            role="status"
            aria-live="polite"
            className={`rounded-2xl border p-4 backdrop-blur-md ${
              result.passed
                ? "border-emerald-400/35 bg-emerald-500/15 text-emerald-100"
                : "border-amber-400/35 bg-amber-500/15 text-amber-100"
            }`}
          >
            <div className="flex items-center gap-2 font-bold">
              {result.passed ? (
                <ShieldCheck className="h-5 w-5 text-emerald-300" aria-hidden="true" />
              ) : (
                <ShieldAlert className="h-5 w-5 text-amber-300" aria-hidden="true" />
              )}
              <span>
                {result.passed
                  ? `Verification Passed (${result.score}/${result.total})`
                  : `Score ${result.score}/${result.total} — Need ${requiredScore} to pass`}
              </span>
            </div>
            <ul className="mt-2 space-y-1 text-xs">
              {result.feedback.map((line) => (
                <li key={line} className="flex items-center gap-1.5">
                  <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  {line}
                </li>
              ))}
            </ul>

            {result.passed && result.handover_token && (
              <div className="mt-4">
                <Link
                  href={`/handover/${encodeURIComponent(result.handover_token)}`}
                  className="inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-emerald-400 to-emerald-500 px-5 py-2.5 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(16,185,129,0.35)] transition hover:from-emerald-300 hover:to-emerald-400"
                >
                  Open Secure QR Handover Pass →
                </Link>
              </div>
            )}
          </div>
        )}

        {!result?.passed && (
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(245,158,11,0.3)] transition hover:from-amber-300 hover:to-amber-400 disabled:opacity-60"
          >
            {submitting ? "Verifying with Ownership Guardian..." : "Verify Ownership"}
          </button>
        )}
      </form>
    </section>
  );
}
