"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Bell, CheckCircle2, FileSearch, ShieldCheck, Sparkles, X } from "lucide-react";
import AgentTimeline from "@/components/AgentTimeline";
import ReportCard from "@/components/ReportCard";
import { api, getStoredUser } from "@/lib/api";
import type { AuthUser, MatchSummary, NotificationItem, ReportItem } from "@/lib/types";

export default function DashboardPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [matches, setMatches] = useState<MatchSummary[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingReport, setEditingReport] = useState<ReportItem | null>(null);
  const [editDesc, setEditDesc] = useState("");
  const [editZone, setEditZone] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const loadDashboard = async (activeUser: AuthUser | null) => {
    setLoading(true);
    try {
      if (activeUser) {
        const [myReps, myMatches, notifs] = await Promise.all([
          api.listMyReports(),
          api.listMatches("relevant"),
          api.listNotifications(),
        ]);
        const myReportIds = new Set(myReps.map((r) => r.id));
        setReports(myReps);
        setMatches(
          myMatches.filter(
            (m) => myReportIds.has(m.lost_report_id) || myReportIds.has(m.found_report_id)
          )
        );
        setNotifications(notifs);
      } else {
        const [publicReports, allMatches] = await Promise.all([
          api.listPublicReports(),
          api.listMatches("all"),
        ]);
        setReports(publicReports);
        setMatches(allMatches);
        setNotifications([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const sync = () => {
      const current = getStoredUser();
      setUser(current);
      void loadDashboard(current);
    };
    sync();
    window.addEventListener("khojai-auth-changed", sync);
    window.addEventListener("khojai-reports-changed", sync);
    return () => {
      window.removeEventListener("khojai-auth-changed", sync);
      window.removeEventListener("khojai-reports-changed", sync);
    };
  }, []);

  const handleMarkRead = async (id: string) => {
    const updated = await api.markNotificationRead(id);
    setNotifications((prev) => prev.map((n) => (n.id === id ? updated : n)));
  };

  const handleDeleteReport = async (reportId: string) => {
    await api.deleteReport(reportId);
    window.dispatchEvent(new Event("khojai-reports-changed"));
    await loadDashboard(user);
  };

  const openEditModal = (report: ReportItem) => {
    setEditingReport(report);
    setEditDesc(report.description || "");
    setEditZone(report.zone);
  };

  const handleSaveEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editingReport) return;
    setSavingEdit(true);
    try {
      await api.updateReport(editingReport.id, {
        description: editDesc.trim(),
        zone: editZone.trim(),
      });
      setEditingReport(null);
      window.dispatchEvent(new Event("khojai-reports-changed"));
      await loadDashboard(user);
    } finally {
      setSavingEdit(false);
    }
  };

  const returnedCount = matches.filter((m) => m.status === "returned").length;
  const verifiedCount = matches.filter((m) => m.status === "verified").length;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
            Recovery Command Center
          </p>
          <h1 className="mt-1 text-3xl font-extrabold text-white">
            {user ? `Welcome, ${user.name}` : "KhojAI Recovery Dashboard"}
          </h1>
          <p className="mt-1 text-sm text-slate-300">
            {user
              ? "Manage your submitted lost and found reports, active matches, and verification passes."
              : "Sign in to manage your own lost/found reports and receive live match alerts."}
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          {!user && (
            <Link
              href="/login"
              className="rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-4 py-2.5 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400"
            >
              Sign In / Create Account
            </Link>
          )}
          <Link
            href="/report/lost"
            className="rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-sm font-bold text-white backdrop-blur-md hover:bg-white/20"
          >
            + Report Lost
          </Link>
          <Link
            href="/report/found"
            className="rounded-xl border border-emerald-400/35 bg-emerald-500/20 px-4 py-2.5 text-sm font-bold text-emerald-100 backdrop-blur-md hover:bg-emerald-500/30"
          >
            + Report Found
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      <section aria-label="Recovery statistics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: user ? "My Reports" : "Public Reports", value: reports.length, icon: FileSearch, tone: "text-blue-300 bg-blue-500/20 border-blue-400/30" },
          { label: "AI Matches", value: matches.length, icon: Sparkles, tone: "text-indigo-300 bg-indigo-500/20 border-indigo-400/30" },
          { label: "Verified Passes", value: verifiedCount, icon: ShieldCheck, tone: "text-amber-300 bg-amber-500/20 border-amber-400/30" },
          { label: "Items Returned", value: returnedCount, icon: CheckCircle2, tone: "text-emerald-300 bg-emerald-500/20 border-emerald-400/30" },
        ].map((stat) => (
          <div key={stat.label} className="glass-card rounded-3xl p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wide text-slate-300">
                {stat.label}
              </span>
              <span className={`rounded-xl border p-2 ${stat.tone}`}>
                <stat.icon className="h-4 w-4" aria-hidden="true" />
              </span>
            </div>
            <p className="mt-3 text-3xl font-extrabold text-white">
              {loading ? "—" : stat.value}
            </p>
          </div>
        ))}
      </section>

      <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="space-y-6">
          {/* Matches */}
          <section className="glass-panel rounded-3xl p-6">
            <h2 className="text-xl font-bold text-white">
              {user ? "Your AI Matches" : "Live AI Matches"}
            </h2>
            {matches.length === 0 ? (
              <p className="mt-3 text-sm text-slate-300">
                No matches linked to your reports yet. Browse the{" "}
                <Link href="/board" className="font-bold text-amber-300 underline">
                  Public Board
                </Link>{" "}
                or submit a report to run Matchmaker Agent.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                {matches.map((m) => (
                  <div
                    key={m.id}
                    className="glass-subcard flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="rounded-full border border-emerald-400/35 bg-emerald-500/20 px-2.5 py-0.5 text-xs font-extrabold text-emerald-200">
                          {Math.round(m.score)}% {m.label}
                        </span>
                        <span className="rounded-full border border-white/15 bg-white/10 px-2.5 py-0.5 text-[11px] font-bold uppercase text-slate-200">
                          {m.status}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-slate-200">
                        {m.explanation || "Gemini Matchmaker found high multi-modal alignment."}
                      </p>
                    </div>

                    <div className="flex gap-2">
                      <Link
                        href={`/match/${m.id}`}
                        className="rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-xs font-bold text-white hover:bg-white/20"
                      >
                        Open Match Detail
                      </Link>
                      {m.status === "pending" && (
                        <Link
                          href={`/verify/${m.id}`}
                          className="rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:from-amber-300 hover:to-amber-400"
                        >
                          Verify Ownership
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Notifications */}
          {notifications.length > 0 && (
            <section className="glass-panel rounded-3xl p-6">
              <h2 className="flex items-center gap-2 text-lg font-bold text-white">
                <Bell className="h-5 w-5 text-amber-400" aria-hidden="true" />
                Notification Agent Alerts
              </h2>
              <ul className="mt-4 space-y-3">
                {notifications.map((n) => (
                  <li
                    key={n.id}
                    className={`flex items-start justify-between gap-3 rounded-2xl border p-4 backdrop-blur-md ${
                      n.read
                        ? "border-white/10 bg-white/[0.04]"
                        : "border-amber-400/35 bg-amber-500/15"
                    }`}
                  >
                    <div>
                      <p className="text-sm font-bold text-white">{n.title}</p>
                      <p className="mt-0.5 text-xs text-slate-300">{n.body}</p>
                    </div>
                    {!n.read && (
                      <button
                        type="button"
                        onClick={() => void handleMarkRead(n.id)}
                        className="shrink-0 rounded-lg border border-white/20 bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
                      >
                        Mark read
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>

        <AgentTimeline
          steps={[
            {
              name: "Intake Agent",
              description: "Structured lost/found report and coordinates.",
              status: reports.length > 0 ? "completed" : "waiting",
            },
            {
              name: "Gemini Vision Detective",
              description: "Extracted category, colour, brand, OCR text, and Item DNA.",
              status: reports.length > 0 ? "completed" : "locked",
            },
            {
              name: "Matchmaker Agent",
              description: "Scored candidates with weighted similarity and generated explanation.",
              status: matches.length > 0 ? "completed" : reports.length > 0 ? "waiting" : "locked",
            },
            {
              name: "Location Intelligence",
              description: "Verified distance and time plausibility on Google Maps.",
              status: matches.length > 0 ? "completed" : "locked",
            },
            {
              name: "Ownership Guardian",
              description: "Awaiting or verifying 2/3 hidden-clue answers.",
              status:
                verifiedCount > 0 || returnedCount > 0
                  ? "completed"
                  : matches.length > 0
                  ? "waiting"
                  : "locked",
            },
            {
              name: "Recovery Coordinator",
              description: "Signed one-time QR handover at pickup security desk.",
              status: returnedCount > 0 ? "completed" : verifiedCount > 0 ? "running" : "locked",
            },
          ]}
        />
      </div>

      <section className="space-y-4">
        <h2 className="text-xl font-bold text-white">
          {user ? "Your Submitted Reports" : "Recent Public Reports"}
        </h2>
        {reports.length === 0 ? (
          <div className="glass-card rounded-3xl p-8 text-center">
            <p className="text-sm font-semibold text-slate-200">
              You haven&apos;t submitted any reports yet.
            </p>
            <div className="mt-4 flex justify-center gap-3">
              <Link
                href="/report/lost"
                className="rounded-xl bg-amber-400 px-4 py-2 text-xs font-bold text-slate-950"
              >
                Report Lost Item
              </Link>
              <Link
                href="/report/found"
                className="rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-xs font-bold text-white"
              >
                Report Found Item
              </Link>
            </div>
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {reports.map((report) => (
              <ReportCard
                key={report.id}
                report={report}
                actionHref={
                  report.matched_match_id ? `/match/${report.matched_match_id}` : "/board"
                }
                actionLabel={
                  report.matched_match_id ? "View Match Detail" : "Browse Public Board"
                }
                onEdit={user ? openEditModal : undefined}
                onDelete={user ? (id) => void handleDeleteReport(id) : undefined}
              />
            ))}
          </div>
        )}
      </section>

      {editingReport && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="edit-report-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
        >
          <form onSubmit={handleSaveEdit} className="glass-panel relative w-full max-w-md space-y-4 rounded-3xl p-6">
            <button
              type="button"
              onClick={() => setEditingReport(null)}
              aria-label="Close edit modal"
              className="absolute right-4 top-4 rounded-lg p-1.5 text-slate-300 hover:bg-white/10"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
            <h2 id="edit-report-title" className="text-lg font-bold text-white">
              Edit Report ({editingReport.category})
            </h2>
            <div>
              <label htmlFor="edit-zone-input" className="block text-xs font-bold uppercase text-slate-200">
                Location / Zone
              </label>
              <input
                id="edit-zone-input"
                type="text"
                required
                value={editZone}
                onChange={(e) => setEditZone(e.target.value)}
                className="glass-input mt-1 w-full rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="edit-desc-input" className="block text-xs font-bold uppercase text-slate-200">
                Description
              </label>
              <textarea
                id="edit-desc-input"
                rows={3}
                required
                value={editDesc}
                onChange={(e) => setEditDesc(e.target.value)}
                className="glass-input mt-1 w-full rounded-xl px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={savingEdit}
              className="w-full rounded-xl bg-amber-400 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-amber-300"
            >
              {savingEdit ? "Saving & Re-matching..." : "Save Changes"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
