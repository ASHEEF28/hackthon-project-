"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { QrCode, RotateCcw, Shield, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import GeminiControlModal from "@/components/GeminiControlModal";
import GoogleMapView from "@/components/GoogleMapView";
import { api, getStoredUser, setStoredAuth } from "@/lib/api";
import type { AdminOverview } from "@/lib/types";

export default function AdminDashboardPage() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [aiModalOpen, setAiModalOpen] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [resetNotice, setResetNotice] = useState<string | null>(null);

  const loadOverview = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getAdminOverview();
      setOverview(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Admin authorization required");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const user = getStoredUser();
    if (!user || user.role !== "admin") {
      setLoading(false);
      setError("Admin privileges required to inspect campus security overview.");
      return;
    }
    void loadOverview();
  }, []);

  const handleDemoAdminLogin = async () => {
    const auth = await api.demoLogin("admin@khojai.demo");
    setStoredAuth(auth.access_token, auth.user);
    await loadOverview();
  };

  const handleResetDemo = async () => {
    setResetting(true);
    setResetNotice(null);
    try {
      const res = await api.adminResetDemo();
      setResetNotice(res.message);
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed");
    } finally {
      setResetting(false);
    }
  };

  const handleClearDemo = async () => {
    setResetting(true);
    setResetNotice(null);
    try {
      const res = await api.adminClearDemo();
      setResetNotice(res.message);
      window.dispatchEvent(new Event("khojai-reports-changed"));
      await loadOverview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Clear failed");
    } finally {
      setResetting(false);
    }
  };

  if (loading) {
    return <div className="glass-card h-96 animate-pulse rounded-3xl" />;
  }

  if (error || !overview) {
    return (
      <div className="glass-panel mx-auto max-w-xl rounded-3xl p-8 text-center">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-amber-400/35 bg-amber-500/20 text-amber-300">
          <Shield className="h-6 w-6" aria-hidden="true" />
        </span>
        <h1 className="mt-4 text-2xl font-bold text-white">Security Admin Access</h1>
        <p className="mt-2 text-sm text-slate-300">{error}</p>
        <button
          type="button"
          onClick={handleDemoAdminLogin}
          className="mt-6 rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400"
        >
          Sign in as Security Admin (Demo)
        </button>
      </div>
    );
  }

  const mapPins = overview.reports
    .filter((r) => typeof r.lat === "number" && typeof r.lng === "number")
    .map((r) => ({
      lat: Number(r.lat),
      lng: Number(r.lng),
      label: `${r.type.toUpperCase()}: ${r.category} (${r.zone})`,
      zone: r.zone,
      kind: (r.type === "lost" ? "lost" : "found") as "lost" | "found",
    }));

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
            Security Desk Operations
          </p>
          <h1 className="mt-1 text-3xl font-extrabold text-white">
            Admin Recovery Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-300">
            Signed in as {overview.stats.admin_name}. Inspect campus clusters and redeem QR handover tokens.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => void handleClearDemo()}
            disabled={resetting}
            className="inline-flex items-center gap-2 rounded-2xl border border-red-400/35 bg-red-500/15 px-4 py-3 text-sm font-bold text-red-100 backdrop-blur-md hover:bg-red-500/25 disabled:opacity-60"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
            Start Fresh (Clear Items)
          </button>
          <button
            type="button"
            onClick={() => void handleResetDemo()}
            disabled={resetting}
            className="inline-flex items-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-4 py-3 text-sm font-bold text-white backdrop-blur-md hover:bg-white/20 disabled:opacity-60"
          >
            <RotateCcw className="h-4 w-4" aria-hidden="true" />
            {resetting ? "Working..." : "Load Sample Demo Items"}
          </button>
          <button
            type="button"
            onClick={() => setAiModalOpen(true)}
            className="inline-flex items-center gap-2 rounded-2xl border border-indigo-400/35 bg-indigo-500/20 px-4 py-3 text-sm font-bold text-indigo-100 backdrop-blur-md hover:bg-indigo-500/30"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Configure / Verify Gemini Key
          </button>
          <Link
            href="/admin/scan"
            className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400"
          >
            <QrCode className="h-4 w-4" aria-hidden="true" />
            Open QR Handover Scanner
          </Link>
        </div>
      </div>

      {resetNotice && (
        <div role="status" className="glass-card rounded-2xl border-emerald-400/35 bg-emerald-500/15 px-4 py-3 text-xs font-bold text-emerald-200">
          {resetNotice}
        </div>
      )}

      {/* Stats */}
      <section aria-label="Admin recovery metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          { label: "Total Reports", value: overview.stats.total_reports },
          { label: "Open Items", value: overview.stats.open_reports },
          { label: "Pending Matches", value: overview.stats.matched_count },
          { label: "Verified Claims", value: overview.stats.verified_count },
          { label: "Returned Cases", value: overview.stats.returned_count },
        ].map((item) => (
          <div key={item.label} className="glass-card rounded-3xl p-5">
            <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
              {item.label}
            </p>
            <p className="mt-2 text-3xl font-extrabold text-white">{item.value}</p>
          </div>
        ))}
      </section>

      {/* Google Map */}
      <GoogleMapView
        desk={{
          lat: 17.4417,
          lng: 78.3516,
          label: "Library Security Desk",
          zone: "Library Security Desk",
        }}
        extraPoints={mapPins}
      />

      {/* Matches & Handovers Queue */}
      <section className="glass-panel rounded-3xl p-6">
        <h2 className="flex items-center gap-2 text-xl font-bold text-white">
          <ShieldCheck className="h-5 w-5 text-emerald-400" aria-hidden="true" />
          Active Match &amp; Handover Queue
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-white/10 text-xs uppercase text-slate-300">
                <th className="py-3 pr-4">Item</th>
                <th className="py-3 pr-4">Lost → Found Route</th>
                <th className="py-3 pr-4">Score</th>
                <th className="py-3 pr-4">Status</th>
                <th className="py-3">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10">
              {overview.matches.map((m) => (
                <tr key={m.id}>
                  <td className="py-3 pr-4 font-semibold text-white">
                    {m.item_title || "Matched Item"}
                  </td>
                  <td className="py-3 pr-4 text-xs text-slate-200">
                    {m.lost_zone || "?"} → {m.found_zone || "?"}
                  </td>
                  <td className="py-3 pr-4 font-bold text-white">{Math.round(m.score)}%</td>
                  <td className="py-3 pr-4">
                    <span className="rounded-full border border-white/15 bg-white/10 px-2.5 py-1 text-xs font-bold uppercase text-slate-100">
                      {m.status}
                    </span>
                  </td>
                  <td className="py-3">
                    <Link
                      href={`/match/${m.id}`}
                      className="text-xs font-bold text-amber-300 hover:underline"
                    >
                      Inspect Match →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <GeminiControlModal open={aiModalOpen} onClose={() => setAiModalOpen(false)} />
    </div>
  );
}
