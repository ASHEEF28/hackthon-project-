"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowRight, Clock, MapPin, MessageSquare, Navigation, Send, Sparkles } from "lucide-react";
import AgentTimeline from "@/components/AgentTimeline";
import GoogleMapView from "@/components/GoogleMapView";
import MatchScoreRing from "@/components/MatchScoreRing";
import ReportCard from "@/components/ReportCard";
import { api, getStoredUser } from "@/lib/api";
import type { MatchDetail, MatchNote } from "@/lib/types";
import { formatDistance, formatTimeGap } from "@/lib/utils";

const BREAKDOWN_LABELS: Array<{ key: keyof MatchDetail["breakdown"]; label: string; weight: string }> = [
  { key: "image", label: "Image / Visual clues", weight: "35%" },
  { key: "text", label: "Text similarity", weight: "25%" },
  { key: "location", label: "Location proximity", weight: "15%" },
  { key: "time", label: "Time plausibility", weight: "10%" },
  { key: "features", label: "Unique features", weight: "10%" },
  { key: "category_brand", label: "Category & brand", weight: "5%" },
];

export default function MatchDetailPage() {
  const params = useParams<{ id: string }>();
  const matchId = params.id;
  const [match, setMatch] = useState<MatchDetail | null>(null);
  const [notes, setNotes] = useState<MatchNote[]>([]);
  const [noteInput, setNoteInput] = useState("");
  const [sendingNote, setSendingNote] = useState(false);
  const [canRelayNotes, setCanRelayNotes] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!matchId) return;
    setLoading(true);
    api
      .getMatchDetail(matchId)
      .then((data) => {
        setMatch(data);
        if (getStoredUser()) {
          api
            .listMatchNotes(matchId)
            .then((n) => {
              setNotes(n);
              setCanRelayNotes(true);
            })
            .catch(() => setCanRelayNotes(false));
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load match"))
      .finally(() => setLoading(false));
  }, [matchId]);

  const handleSendNote = async (e: FormEvent) => {
    e.preventDefault();
    if (!noteInput.trim()) return;
    setSendingNote(true);
    try {
      const created = await api.addMatchNote(matchId, noteInput.trim());
      setNotes((prev) => [...prev, created]);
      setNoteInput("");
    } catch {
      // ignore note errors
    } finally {
      setSendingNote(false);
    }
  };

  if (loading) {
    return <div className="glass-card h-96 animate-pulse rounded-3xl" />;
  }

  if (error || !match) {
    return (
      <div role="alert" className="glass-panel rounded-3xl border-red-400/35 bg-red-500/15 p-6 text-red-200">
        {error || "Match not found."}
      </div>
    );
  }

  const loc = match.location_intelligence;

  return (
    <div className="space-y-8">
      {/* Header + Action CTA */}
      <div className="glass-panel flex flex-wrap items-center justify-between gap-4 rounded-3xl p-6">
        <MatchScoreRing score={match.score} label={match.label} />

        <div className="flex flex-wrap gap-3">
          {match.handover_token ? (
            <Link
              href={`/handover/${encodeURIComponent(match.handover_token)}`}
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-emerald-400 to-emerald-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(16,185,129,0.35)] hover:from-emerald-300 hover:to-emerald-400"
            >
              Open Verified QR Handover Pass
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          ) : (
            <Link
              href={`/verify/${match.id}`}
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-amber-400 to-amber-500 px-6 py-3 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(245,158,11,0.35)] hover:from-amber-300 hover:to-amber-400"
            >
              Verify Ownership (3 Questions)
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          )}
        </div>
      </div>

      {/* Explainable Match Card + Spatial Stats */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="glass-card rounded-3xl p-6">
          <div className="flex items-center justify-between gap-2">
            <h1 className="text-xl font-bold text-white">Why this matched</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-indigo-400/35 bg-indigo-500/20 px-3 py-1 text-xs font-bold text-indigo-200">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Gemini Explanation
            </span>
          </div>
          <p className="glass-subcard mt-3 rounded-2xl p-4 text-sm leading-relaxed text-slate-200">
            {match.explanation}
          </p>

          <h2 className="mt-5 text-sm font-bold uppercase tracking-wider text-slate-400">
            Score Breakdown
          </h2>
          <div className="mt-3 space-y-3">
            {BREAKDOWN_LABELS.map((item) => {
              const val = Math.round(match.breakdown[item.key] || 0);
              return (
                <div key={item.key}>
                  <div className="flex justify-between text-xs font-semibold text-slate-300">
                    <span>
                      {item.label} <span className="text-slate-400">(weight {item.weight})</span>
                    </span>
                    <span className="font-bold text-white">{val}%</span>
                  </div>
                  <div className="mt-1 h-2 overflow-hidden rounded-full bg-white/10">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-indigo-400 via-sky-400 to-amber-400"
                      style={{ width: `${Math.min(100, val)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <section className="glass-card space-y-4 rounded-3xl p-6">
          <h2 className="text-xl font-bold text-white">
            Location &amp; Temporal Intelligence
          </h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-2xl border border-blue-400/25 bg-blue-500/10 p-4 backdrop-blur-md">
              <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-blue-300">
                <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                Lost near
              </p>
              <p className="mt-1 text-base font-bold text-white">{loc.lost_zone}</p>
            </div>
            <div className="rounded-2xl border border-emerald-400/25 bg-emerald-500/10 p-4 backdrop-blur-md">
              <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-emerald-300">
                <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                Found near
              </p>
              <p className="mt-1 text-base font-bold text-white">{loc.found_zone}</p>
            </div>
            <div className="glass-subcard rounded-2xl p-4">
              <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-slate-300">
                <Navigation className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
                Distance
              </p>
              <p className="mt-1 text-base font-bold text-white">
                {formatDistance(loc.distance_m)}
              </p>
            </div>
            <div className="glass-subcard rounded-2xl p-4">
              <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-slate-300">
                <Clock className="h-3.5 w-3.5 text-indigo-300" aria-hidden="true" />
                Time gap
              </p>
              <p className="mt-1 text-base font-bold text-white">
                {formatTimeGap(loc.time_gap_minutes)}
              </p>
            </div>
          </div>

          <div className="flex items-center justify-between rounded-2xl border border-emerald-400/30 bg-emerald-500/15 px-4 py-3 text-sm backdrop-blur-md">
            <span className="font-semibold text-emerald-100">Location Plausibility</span>
            <span className="rounded-full bg-emerald-400 px-3 py-0.5 text-xs font-bold text-slate-950">
              {loc.plausibility}
            </span>
          </div>

          <div className="rounded-2xl border border-amber-400/30 bg-amber-500/15 px-4 py-3 text-sm backdrop-blur-md">
            <p className="text-xs font-bold uppercase text-amber-200">Recommended Pickup Desk</p>
            <p className="mt-0.5 font-bold text-white">{loc.pickup_desk.label}</p>
          </div>
        </section>
      </div>

      {/* Google Maps Component */}
      <GoogleMapView
        lost={loc.lost_point}
        found={loc.found_point}
        desk={loc.pickup_desk}
        distanceMeters={loc.distance_m}
        timeGapMinutes={loc.time_gap_minutes}
        plausibility={loc.plausibility}
      />

      {/* Side by Side Reports & Agent Timeline */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="grid gap-4 sm:grid-cols-2">
          <ReportCard report={match.lost_report} />
          <ReportCard report={match.found_report} />
        </div>
        <AgentTimeline steps={match.agent_timeline} />
      </div>

      {/* Anonymous Pickup Relay Notes */}
      {canRelayNotes && (
        <section aria-label="Anonymous pickup coordination" className="glass-panel rounded-3xl p-6">
          <div className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-amber-400" aria-hidden="true" />
            <h2 className="text-lg font-bold text-white">
              Anonymous Safe Pickup Relay
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-300">
            Coordinate pickup time at the security desk without sharing personal emails or phone numbers.
          </p>

          <div className="mt-4 space-y-2.5">
            {notes.length === 0 ? (
              <p className="text-xs text-slate-300">No coordination notes yet.</p>
            ) : (
              notes.map((n) => (
                <div key={n.id} className="glass-subcard rounded-2xl px-4 py-2.5 text-sm">
                  <span className="text-xs font-bold text-amber-300">{n.author_role}: </span>
                  <span className="text-slate-100">{n.message}</span>
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleSendNote} className="mt-4 flex gap-2">
            <label htmlFor="pickup-note-input" className="sr-only">
              Send anonymous pickup coordination note
            </label>
            <input
              id="pickup-note-input"
              type="text"
              value={noteInput}
              onChange={(e) => setNoteInput(e.target.value)}
              placeholder="e.g. Left at Library Security Desk; available 5:00 PM today."
              className="glass-input flex-1 rounded-xl px-3.5 py-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={sendingNote || !noteInput.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-amber-400 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-300 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
              Send
            </button>
          </form>
        </section>
      )}
    </div>
  );
}
