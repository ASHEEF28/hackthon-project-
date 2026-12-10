"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, LogOut, Menu, SearchCheck, Shield, Sparkles, UserCheck, X } from "lucide-react";
import GeminiControlModal from "@/components/GeminiControlModal";
import { api, clearStoredAuth, getStoredUser } from "@/lib/api";
import type { AuthUser, NotificationItem } from "@/lib/types";

const NAV_LINKS = [
  { href: "/board", label: "Public Board" },
  { href: "/report/lost", label: "Report Lost" },
  { href: "/report/found", label: "Report Found" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/admin", label: "Admin" },
];

export default function Navbar() {
  const pathname = usePathname();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [open, setOpen] = useState(false);
  const [aiLive, setAiLive] = useState<boolean>(false);
  const [aiModalOpen, setAiModalOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [bellOpen, setBellOpen] = useState(false);

  useEffect(() => {
    const syncUser = () => {
      const current = getStoredUser();
      setUser(current);
      if (current) {
        api.listNotifications().then(setNotifications).catch(() => setNotifications([]));
      } else {
        setNotifications([]);
      }
    };

    const syncAi = () => {
      api
        .getAiStatus()
        .then((s) => setAiLive(s.gemini_configured))
        .catch(() => setAiLive(false));
    };

    syncUser();
    syncAi();
    const onFocus = () => {
      if (getStoredUser()) {
        api.listNotifications().then(setNotifications).catch(() => undefined);
      }
    };

    window.addEventListener("focus", onFocus);
    window.addEventListener("khojai-auth-changed", syncUser);
    window.addEventListener("khojai-reports-changed", syncUser);
    window.addEventListener("khojai-ai-changed", syncAi);
    return () => {
      window.removeEventListener("focus", onFocus);
      window.removeEventListener("khojai-auth-changed", syncUser);
      window.removeEventListener("khojai-reports-changed", syncUser);
      window.removeEventListener("khojai-ai-changed", syncAi);
    };
  }, []);

  const unreadCount = notifications.filter((n) => !n.read).length;

  const handleMarkRead = async (id: string) => {
    try {
      const updated = await api.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? updated : n)));
    } catch {
      // ignore
    }
  };

  return (
    <>
      <header className="sticky top-3 z-40 mx-auto max-w-7xl px-4 sm:px-6">
        <div className="glass-panel flex items-center justify-between gap-4 rounded-2xl px-4 py-2.5 sm:px-5">
          <Link
            href="/"
            className="flex items-center gap-2.5 rounded-xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-amber-400"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-amber-600 text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.45)]">
              <SearchCheck className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <span className="text-lg font-extrabold tracking-tight text-white">
                Khoj<span className="text-amber-400">AI</span>
              </span>
              <span className="hidden text-[11px] font-medium text-slate-300/80 sm:block">
                Lost &amp; Found Detective
              </span>
            </div>
          </Link>

          <nav aria-label="Main navigation" className="hidden items-center gap-1 md:flex">
            {NAV_LINKS.map((link) => {
              const active = pathname === link.href || pathname.startsWith(`${link.href}/`);
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  className={`rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                    active
                      ? "bg-white/15 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.28)] ring-1 ring-white/25"
                      : "text-slate-300 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>

          <div className="hidden items-center gap-2 md:flex">
            <button
              type="button"
              onClick={() => setAiModalOpen(true)}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-bold backdrop-blur-md transition ${
                aiLive
                  ? "border-emerald-400/40 bg-emerald-500/20 text-emerald-200 hover:bg-emerald-500/30"
                  : "border-indigo-400/40 bg-indigo-500/20 text-indigo-100 hover:bg-indigo-500/30"
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {aiLive ? "Gemini Live" : "Connect Gemini"}
            </button>

            {user && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setBellOpen((v) => !v)}
                  aria-label={`Notifications (${unreadCount} unread)`}
                  aria-expanded={bellOpen}
                  className="relative rounded-xl border border-white/15 bg-white/10 p-2 text-slate-200 hover:bg-white/20"
                >
                  <Bell className="h-4 w-4" aria-hidden="true" />
                  {unreadCount > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-4 min-w-[1rem] items-center justify-center rounded-full bg-amber-400 px-1 text-[10px] font-extrabold text-slate-950">
                      {unreadCount}
                    </span>
                  )}
                </button>

                {bellOpen && (
                  <div className="glass-panel absolute right-0 mt-2 w-80 rounded-2xl p-3 shadow-2xl">
                    <div className="mb-2 flex items-center justify-between border-b border-white/10 pb-2 text-xs font-bold text-white">
                      <span>Match &amp; Handover Alerts</span>
                      <span className="text-amber-300">{unreadCount} unread</span>
                    </div>
                    {notifications.length === 0 ? (
                      <p className="py-3 text-center text-xs text-slate-400">No alerts yet.</p>
                    ) : (
                      <ul className="max-h-64 space-y-2 overflow-y-auto text-xs">
                        {notifications.map((n) => (
                          <li
                            key={n.id}
                            className={`rounded-xl border p-2.5 ${
                              n.read
                                ? "border-white/10 bg-white/[0.03] text-slate-300"
                                : "border-amber-400/35 bg-amber-500/15 text-white"
                            }`}
                          >
                            <p className="font-bold">{n.title}</p>
                            <p className="mt-0.5 text-[11px] text-slate-300">{n.body}</p>
                            <div className="mt-2 flex items-center justify-between">
                              {n.match_id && (
                                <Link
                                  href={`/match/${n.match_id}`}
                                  onClick={() => setBellOpen(false)}
                                  className="font-bold text-amber-300 hover:underline"
                                >
                                  View Match →
                                </Link>
                              )}
                              {!n.read && (
                                <button
                                  type="button"
                                  onClick={() => void handleMarkRead(n.id)}
                                  className="text-[11px] font-semibold text-slate-300 hover:text-white"
                                >
                                  Mark read
                                </button>
                              )}
                            </div>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>
            )}

            {user ? (
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-bold text-slate-100 backdrop-blur-md">
                  {user.role === "admin" ? (
                    <Shield className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
                  ) : (
                    <UserCheck className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
                  )}
                  {user.name}
                </span>
                <button
                  type="button"
                  onClick={() => clearStoredAuth()}
                  aria-label="Sign out"
                  className="rounded-xl p-2 text-slate-300 transition hover:bg-white/10 hover:text-white"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            ) : (
              <Link
                href="/login"
                className="rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-4 py-2 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.35)] transition hover:from-amber-300 hover:to-amber-400"
              >
                Demo Sign In
              </Link>
            )}
          </div>

          <button
            type="button"
            className="rounded-xl p-2 text-slate-200 hover:bg-white/10 md:hidden"
            aria-expanded={open}
            aria-label="Toggle navigation menu"
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>

        {open && (
          <nav
            aria-label="Mobile navigation"
            className="glass-panel mt-2 rounded-2xl px-4 py-3 md:hidden"
          >
            <div className="flex flex-col gap-1">
              {NAV_LINKS.map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={() => setOpen(false)}
                  className="rounded-xl px-3 py-2 text-sm font-semibold text-slate-200 hover:bg-white/10 hover:text-white"
                >
                  {link.label}
                </Link>
              ))}
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  setAiModalOpen(true);
                }}
                className="mt-1 rounded-xl border border-indigo-400/35 bg-indigo-500/20 px-3 py-2 text-center text-xs font-bold text-indigo-100"
              >
                {aiLive ? "Gemini Live Connected" : "Connect Real Gemini Key"}
              </button>
              <Link
                href="/login"
                onClick={() => setOpen(false)}
                className="mt-2 rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-3 py-2 text-center text-sm font-bold text-slate-950"
              >
                {user ? `Signed in: ${user.name}` : "Demo Sign In"}
              </Link>
            </div>
          </nav>
        )}
      </header>

      <GeminiControlModal open={aiModalOpen} onClose={() => setAiModalOpen(false)} />
    </>
  );
}
