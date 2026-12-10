"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Search, Sparkles } from "lucide-react";
import ReportCard from "@/components/ReportCard";
import { api, getStoredUser } from "@/lib/api";
import type { ReportItem } from "@/lib/types";

export default function PublicBoardPage() {
  const router = useRouter();
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [relevanceById, setRelevanceById] = useState<Record<string, { score: number; method: string }>>({});
  const [filterType, setFilterType] = useState<"all" | "found" | "lost">("all");
  const [query, setQuery] = useState("");
  const [semanticMode, setSemanticMode] = useState(true);
  const [loading, setLoading] = useState(true);
  const [claimingId, setClaimingId] = useState<string | null>(null);
  const [claimError, setClaimError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);

    const run = async () => {
      try {
        if (semanticMode && query.trim().length >= 2) {
          const ranked = await api.semanticSearch(query.trim());
          if (!active) return;
          const filtered = ranked.filter((item) =>
            filterType === "all" ? true : item.report.type === filterType
          );
          const relMap: Record<string, { score: number; method: string }> = {};
          filtered.forEach((item) => {
            relMap[item.report.id] = { score: item.relevance, method: item.method };
          });
          setRelevanceById(relMap);
          setReports(filtered.map((item) => item.report));
          return;
        }

        const data = await api.listPublicReports({
          report_type: filterType === "all" ? undefined : filterType,
          q: query.trim() || undefined,
        });
        if (!active) return;
        setRelevanceById({});
        setReports(data);
      } catch {
        if (active) setReports([]);
      } finally {
        if (active) setLoading(false);
      }
    };

    const timer = window.setTimeout(() => {
      void run();
    }, 180);

    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [filterType, query, semanticMode]);

  const handleClaimFound = async (report: ReportItem) => {
    setClaimError(null);
    if (!getStoredUser()) {
      router.push("/login");
      return;
    }
    setClaimingId(report.id);
    try {
      const match = await api.claimFoundItem(report.id);
      router.push(`/match/${match.id}`);
    } catch (err) {
      setClaimError(err instanceof Error ? err.message : "Could not initiate claim");
      setClaimingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
            Privacy-First Live Feed
          </p>
          <h1 className="mt-1 text-3xl font-extrabold text-white">
            Public Found &amp; Lost Board
          </h1>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-300">
            <Lock className="h-4 w-4 text-emerald-400" aria-hidden="true" />
            Private verification clues (inner contents, lockscreens, engravings) are stripped server-side.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setSemanticMode((v) => !v)}
            className={`inline-flex items-center gap-1.5 rounded-2xl border px-3.5 py-2 text-xs font-bold backdrop-blur-md transition ${
              semanticMode
                ? "border-indigo-400/40 bg-indigo-500/25 text-indigo-100"
                : "border-white/15 bg-white/5 text-slate-300"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Gemini Semantic Search: {semanticMode ? "ON" : "OFF"}
          </button>

          <div className="glass-panel flex flex-wrap items-center gap-1.5 rounded-2xl p-1.5">
            {(["all", "found", "lost"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setFilterType(tab)}
                className={`rounded-xl px-4 py-2 text-xs font-bold uppercase tracking-wide transition ${
                  filterType === tab
                    ? "bg-white/20 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.28)]"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="relative">
        <label htmlFor="board-search" className="sr-only">
          Search items semantically by description, brand, colour, OCR tag, or location
        </label>
        <Search className="pointer-events-none absolute left-4 top-3.5 h-5 w-5 text-slate-400" aria-hidden="true" />
        <input
          id="board-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search any reported item (e.g. 'black Sony headphones', 'keys', 'cafeteria')..."
          className="glass-input w-full rounded-2xl py-3 pl-12 pr-4 text-sm"
        />
      </div>

      {claimError && (
        <div role="alert" className="glass-card rounded-2xl border-red-400/35 bg-red-500/15 p-3 text-xs font-semibold text-red-200">
          {claimError}
        </div>
      )}

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((idx) => (
            <div key={idx} className="glass-card h-80 animate-pulse rounded-3xl" />
          ))}
        </div>
      ) : reports.length === 0 ? (
        <div className="glass-panel rounded-3xl p-10 text-center">
          <p className="text-base font-bold text-white">No reports posted yet</p>
          <p className="mt-1 text-sm text-slate-300">
            Be the first to report a lost or found item.
          </p>
          <div className="mt-5 flex justify-center gap-3">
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
          {reports.map((report) => {
            const rel = relevanceById[report.id];
            const hasMatch = Boolean(report.matched_match_id);
            const canClaimFound = !hasMatch && report.type === "found" && report.status === "open";

            return (
              <div key={report.id} className="space-y-2">
                {rel && (
                  <div className="flex items-center justify-between px-2 text-[11px] font-bold text-indigo-200">
                    <span>{Math.round(rel.score * 100)}% Semantic Relevance</span>
                    <span className="text-slate-400">{rel.method}</span>
                  </div>
                )}
                <ReportCard
                  report={report}
                  actionHref={
                    hasMatch
                      ? `/match/${report.matched_match_id}`
                      : report.type === "lost"
                      ? "/report/found"
                      : undefined
                  }
                  actionLabel={
                    hasMatch
                      ? "View AI Match Analysis"
                      : canClaimFound
                      ? "This Is Mine — Claim & Verify"
                      : "I Found This Item"
                  }
                  onActionClick={canClaimFound ? () => void handleClaimFound(report) : undefined}
                  actionBusy={claimingId === report.id}
                />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
