"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { KeyRound, Shield, User, UserCheck } from "lucide-react";
import { api, setStoredAuth } from "@/lib/api";
import { isSupabaseEnabled, supabase } from "@/lib/supabase";

const DEMO_PERSONAS = [
  {
    name: "Aarav Owner",
    email: "owner@khojai.demo",
    role: "user",
    summary: "Sample owner persona for quick stage testing.",
    icon: User,
  },
  {
    name: "Meera Finder",
    email: "finder@khojai.demo",
    role: "user",
    summary: "Sample finder persona for quick stage testing.",
    icon: UserCheck,
  },
  {
    name: "Security Admin",
    email: "admin@khojai.demo",
    role: "admin",
    summary: "Security desk officer to scan QR tokens and reset/clear data.",
    icon: Shield,
  },
];

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("register");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleAccountSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);

    if (isSupabaseEnabled && supabase) {
      setLoading("supabase");
      const { error: supaError } = await supabase.auth.signInWithOtp({
        email: email.trim(),
      });
      setLoading(null);
      if (supaError) {
        setError(supaError.message);
        return;
      }
      setNotice("Magic login link sent via Supabase Auth.");
      return;
    }

    setLoading("auth");
    try {
      const resp =
        mode === "register"
          ? await api.register(name.trim(), email.trim(), password)
          : await api.login(email.trim(), password);
      setStoredAuth(resp.access_token, resp.user);
      router.push(resp.user.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(null);
    }
  };

  const signInWithPersona = async (personaEmail: string, personaName?: string) => {
    setError(null);
    setNotice(null);
    setLoading(personaEmail);
    try {
      const resp = await api.demoLogin(personaEmail, personaName);
      setStoredAuth(resp.access_token, resp.user);
      router.push(resp.user.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
          Account &amp; Role Authentication
        </p>
        <h1 className="mt-1 text-3xl font-extrabold text-white">
          Sign in or Create Your Account
        </h1>
        <p className="mt-1 text-sm text-slate-300">
          Create your own user account to report lost or found items, claim matches, and track QR handovers.
        </p>
      </div>

      {/* Primary Real Account Sign In / Registration */}
      <section className="glass-panel rounded-3xl p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-amber-400" aria-hidden="true" />
            <h2 className="text-lg font-bold text-white">
              {isSupabaseEnabled
                ? "Supabase Auth"
                : mode === "register"
                ? "Create New Account"
                : "Sign In with Email & Password"}
            </h2>
          </div>

          {!isSupabaseEnabled && (
            <div className="glass-subcard flex rounded-xl p-1 text-xs font-bold">
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError(null);
                }}
                className={`rounded-lg px-3 py-1.5 transition ${
                  mode === "register" ? "bg-white/20 text-white" : "text-slate-300"
                }`}
              >
                Create Account
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError(null);
                }}
                className={`rounded-lg px-3 py-1.5 transition ${
                  mode === "login" ? "bg-white/20 text-white" : "text-slate-300"
                }`}
              >
                Sign In
              </button>
            </div>
          )}
        </div>

        <form onSubmit={handleAccountSubmit} className="grid gap-4 sm:grid-cols-2">
          {mode === "register" && !isSupabaseEnabled && (
            <div>
              <label htmlFor="login-name" className="block text-xs font-bold uppercase text-slate-300">
                Full Name
              </label>
              <input
                id="login-name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Riya Sharma"
                className="glass-input mt-1 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>
          )}

          <div>
            <label htmlFor="login-email" className="block text-xs font-bold uppercase text-slate-300">
              Email Address
            </label>
            <input
              id="login-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="glass-input mt-1 w-full rounded-xl px-3.5 py-2.5 text-sm"
            />
          </div>

          {!isSupabaseEnabled && (
            <div>
              <label htmlFor="login-password" className="block text-xs font-bold uppercase text-slate-300">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 6 characters"
                className="glass-input mt-1 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>
          )}

          <div className="flex items-end sm:col-span-2">
            <button
              type="submit"
              disabled={loading !== null}
              className="w-full rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400 disabled:opacity-60"
            >
              {loading === "auth"
                ? "Authenticating..."
                : mode === "register"
                ? "Create Account & Continue"
                : "Sign In"}
            </button>
          </div>
        </form>

        {error && (
          <p role="alert" className="mt-3 text-sm font-semibold text-red-300">
            {error}
          </p>
        )}
        {notice && (
          <p role="status" className="mt-3 text-sm font-semibold text-emerald-300">
            {notice}
          </p>
        )}
      </section>

      {/* Secondary Judge / Admin Quick Personas */}
      <section aria-label="Quick demo and admin roles" className="space-y-3">
        <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
          Quick Demo &amp; Security Admin Access
        </p>
        <div className="grid gap-4 md:grid-cols-3">
          {DEMO_PERSONAS.map((persona) => (
            <div
              key={persona.email}
              className="glass-card flex flex-col justify-between rounded-2xl p-4"
            >
              <div>
                <div className="flex items-center gap-2.5">
                  <span
                    className={`inline-flex h-8 w-8 items-center justify-center rounded-xl border ${
                      persona.role === "admin"
                        ? "border-amber-400/35 bg-amber-500/20 text-amber-300"
                        : "border-indigo-400/35 bg-indigo-500/20 text-indigo-300"
                    }`}
                  >
                    <persona.icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <div>
                    <h3 className="text-sm font-bold text-white">{persona.name}</h3>
                    <p className="font-mono text-[11px] text-slate-400">{persona.email}</p>
                  </div>
                </div>
                <p className="mt-2 text-xs text-slate-300">{persona.summary}</p>
              </div>

              <button
                type="button"
                disabled={loading !== null}
                onClick={() => signInWithPersona(persona.email, persona.name)}
                className="mt-4 w-full rounded-xl border border-white/20 bg-white/10 px-3 py-2 text-xs font-bold text-white hover:bg-white/20 disabled:opacity-60"
              >
                {loading === persona.email ? "Signing in..." : `Sign in as ${persona.name}`}
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
