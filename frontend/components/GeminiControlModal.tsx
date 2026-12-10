"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { CheckCircle2, KeyRound, Loader2, ShieldAlert, Sparkles, X } from "lucide-react";
import { api, getStoredUser, setStoredAuth } from "@/lib/api";
import type { AIStatus } from "@/lib/types";

interface GeminiControlModalProps {
  open: boolean;
  onClose: () => void;
}

export default function GeminiControlModal({ open, onClose }: GeminiControlModalProps) {
  const [status, setStatus] = useState<AIStatus | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [persistToEnv, setPersistToEnv] = useState(true);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const openerRef = useRef<HTMLElement | null>(null);

  const fetchStatus = async () => {
    try {
      const s = await api.getAiStatus();
      setStatus(s);
    } catch {
      // ignore initial status fetch error if backend offline
    }
  };

  useEffect(() => {
    if (!open) return;
    openerRef.current = document.activeElement as HTMLElement | null;
    setError(null);
    setFeedback(null);
    void fetchStatus();
    const timer = window.setTimeout(() => inputRef.current?.focus(), 20);
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("keydown", onKeyDown);
      openerRef.current?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;

  const ensureAdminSession = async () => {
    const user = getStoredUser();
    if (!user || user.role !== "admin") {
      const auth = await api.demoLogin("admin@khojai.demo");
      setStoredAuth(auth.access_token, auth.user);
    }
  };

  const handleConnect = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    setLoading(true);
    try {
      await ensureAdminSession();
      const res = await api.configureGeminiKey(apiKey.trim(), persistToEnv);
      setApiKey("");
      setFeedback(
        `Connected live to ${res.model} (${res.latency_ms}ms)${
          res.persisted_to_env ? " and saved to backend/.env" : ""
        }.`
      );
      await fetchStatus();
      window.dispatchEvent(new Event("khojai-ai-changed"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to verify Gemini key");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyExisting = async () => {
    setError(null);
    setFeedback(null);
    setLoading(true);
    try {
      await ensureAdminSession();
      const res = await api.verifyGeminiKey();
      if (res.connected) {
        setFeedback(`Live ping succeeded: ${res.model} responded in ${res.latency_ms}ms.`);
      } else {
        setError(res.error || "Gemini ping failed");
      }
      await fetchStatus();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ping failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="gemini-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4 backdrop-blur-sm"
    >
      <div className="glass-panel relative w-full max-w-lg rounded-3xl p-6">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close Gemini settings modal"
          className="absolute right-4 top-4 rounded-xl p-2 text-slate-300 hover:bg-white/10 hover:text-white"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>

        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-amber-500 text-white shadow-[0_0_24px_rgba(99,102,241,0.45)]">
            <Sparkles className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <h2 id="gemini-modal-title" className="text-xl font-bold text-white">
              Real Google Gemini AI Engine
            </h2>
            <p className="text-xs text-slate-300">
              Connect your Google AI Studio key for live vision, embeddings, and AI chat.
            </p>
          </div>
        </div>

        <div className="glass-subcard mt-5 rounded-2xl p-4 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="font-semibold text-slate-300">Connection Status</span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-bold ${
                status?.gemini_configured
                  ? "border-emerald-400/35 bg-emerald-500/20 text-emerald-200"
                  : "border-amber-400/35 bg-amber-500/20 text-amber-200"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  status?.gemini_configured ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {status?.gemini_configured
                ? `Live (${status.active_model})`
                : "Demo Fallback Mode"}
            </span>
          </div>
          {status?.masked_key && (
            <p className="mt-2 font-mono text-slate-300">
              Active key: <span className="text-white">{status.masked_key}</span>
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-1.5">
            {(status?.capabilities || []).map((cap) => (
              <span
                key={cap}
                className="rounded-lg border border-white/10 bg-white/[0.06] px-2 py-0.5 text-[11px] text-slate-200"
              >
                {cap}
              </span>
            ))}
          </div>
        </div>

        <form onSubmit={handleConnect} className="mt-5 space-y-4">
          <div>
            <label htmlFor="gemini-api-key-input" className="block text-xs font-bold uppercase text-slate-200">
              Google Gemini API Key
            </label>
            <div className="relative mt-1.5">
              <KeyRound className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" aria-hidden="true" />
              <input
                ref={inputRef}
                id="gemini-api-key-input"
                type="password"
                required
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="AIzaSy..."
                className="glass-input w-full rounded-xl py-2.5 pl-10 pr-3.5 font-mono text-xs"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={persistToEnv}
              onChange={(e) => setPersistToEnv(e.target.checked)}
              className="h-4 w-4 rounded border-white/20 bg-slate-900 text-amber-400"
            />
            Save key to local <code className="font-mono text-amber-300">backend/.env</code> (gitignored)
          </label>

          {error && (
            <div role="alert" className="flex items-start gap-2 rounded-2xl border border-red-400/35 bg-red-500/15 p-3 text-xs font-semibold text-red-200">
              <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{error}</span>
            </div>
          )}

          {feedback && (
            <div role="status" className="flex items-start gap-2 rounded-2xl border border-emerald-400/35 bg-emerald-500/15 p-3 text-xs font-semibold text-emerald-200">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{feedback}</span>
            </div>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={loading || !apiKey.trim()}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-4 py-2.5 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400 disabled:opacity-60"
            >
              {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
              Test &amp; Connect Gemini
            </button>
            {status?.gemini_configured && (
              <button
                type="button"
                disabled={loading}
                onClick={handleVerifyExisting}
                className="rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-xs font-bold text-white hover:bg-white/20"
              >
                Ping Key
              </button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
