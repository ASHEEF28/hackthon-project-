"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import VerificationQuiz from "@/components/VerificationQuiz";
import { api, getStoredUser, setStoredAuth } from "@/lib/api";
import type { VerificationResult, VerificationStart } from "@/lib/types";

export default function VerifyMatchPage() {
  const params = useParams<{ matchId: string }>();
  const matchId = params.matchId;

  const [quiz, setQuiz] = useState<VerificationStart | null>(null);
  const [result, setResult] = useState<VerificationResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsOwnerAuth, setNeedsOwnerAuth] = useState(false);

  const loadQuiz = async () => {
    setLoading(true);
    setError(null);
    setNeedsOwnerAuth(false);
    try {
      if (!getStoredUser()) {
        setNeedsOwnerAuth(true);
        setLoading(false);
        return;
      }
      const data = await api.getVerificationQuiz(matchId);
      setQuiz(data);
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load verification";
      if (msg.toLowerCase().includes("claimant") || msg.toLowerCase().includes("auth")) {
        setNeedsOwnerAuth(true);
      }
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (matchId) void loadQuiz();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchId]);

  const handleSignInAsOwner = async () => {
    const auth = await api.demoLogin("owner@khojai.demo");
    setStoredAuth(auth.access_token, auth.user);
    await loadQuiz();
  };

  const handleSubmit = async (answers: Array<{ index: number; answer: string }>) => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.submitVerification(matchId, answers);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="glass-card mx-auto h-80 max-w-2xl animate-pulse rounded-3xl" />;
  }

  if (needsOwnerAuth) {
    return (
      <div className="glass-panel mx-auto max-w-xl rounded-3xl p-8 text-center">
        <h1 className="text-2xl font-bold text-white">
          Owner Authentication Required
        </h1>
        <p className="mt-2 text-sm text-slate-300">
          Only the verified item claimant (or Security Admin) can answer Ownership Guardian questions.
        </p>
        {error && (
          <p className="mt-2 text-xs font-semibold text-amber-300">{error}</p>
        )}
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <button
            type="button"
            onClick={handleSignInAsOwner}
            className="rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-2.5 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400"
          >
            Sign in as Aarav Owner (Demo)
          </button>
          <Link
            href="/login"
            className="rounded-xl border border-white/20 bg-white/10 px-5 py-2.5 text-sm font-bold text-white hover:bg-white/20"
          >
            Open Login Page
          </Link>
        </div>
      </div>
    );
  }

  if (!quiz) {
    return (
      <div role="alert" className="glass-panel rounded-3xl border-red-400/35 bg-red-500/15 p-6 text-red-200">
        {error || "Unable to load verification quiz."}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center justify-between">
        <Link
          href={`/match/${matchId}`}
          className="text-sm font-semibold text-slate-300 hover:text-white"
        >
          ← Back to Match Detail
        </Link>
      </div>

      {quiz.passed && quiz.handover_token && !result && (
        <div className="glass-card rounded-3xl border-emerald-400/35 bg-emerald-500/15 p-6">
          <p className="font-bold text-emerald-200">Ownership already verified!</p>
          <Link
            href={`/handover/${encodeURIComponent(quiz.handover_token)}`}
            className="mt-3 inline-block rounded-xl bg-emerald-400 px-4 py-2 text-sm font-bold text-slate-950"
          >
            View QR Handover Pass →
          </Link>
        </div>
      )}

      <VerificationQuiz
        questions={quiz.questions}
        requiredScore={quiz.required_score}
        attempts={quiz.attempts}
        submitting={submitting}
        result={result}
        error={error}
        onSubmit={handleSubmit}
      />
    </div>
  );
}
