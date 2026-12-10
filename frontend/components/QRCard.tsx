"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { CheckCircle2, Clock, Copy, Download, MapPin, ShieldCheck } from "lucide-react";
import { API_BASE } from "@/lib/api";
import type { HandoverStatus } from "@/lib/types";
import { formatCountdown } from "@/lib/utils";

export default function QRCard({ handover }: { handover: HandoverStatus }) {
  const [secondsLeft, setSecondsLeft] = useState(handover.expires_in_seconds);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setSecondsLeft(handover.expires_in_seconds);
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => window.clearInterval(id);
  }, [handover.expires_in_seconds]);

  const qrUrl = `${API_BASE}${handover.qr_image_url}`;
  const isReturned = handover.match_status === "returned" || Boolean(handover.scanned_at);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(handover.token);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // ignore clipboard restrictions
    }
  };

  return (
    <section
      aria-label="Verified owner QR handover pass"
      className="glass-panel mx-auto max-w-xl rounded-3xl p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl border border-emerald-400/35 bg-emerald-500/20 text-emerald-300 shadow-[0_0_20px_rgba(16,185,129,0.25)]">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </span>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-emerald-300">
              Verified Owner
            </p>
            <h2 className="text-xl font-bold text-white">
              {handover.item_summary || "Recovered Item"}
            </h2>
          </div>
        </div>

        <span
          className={`rounded-full border px-3 py-1 text-xs font-bold uppercase backdrop-blur-md ${
            isReturned
              ? "border-emerald-400/40 bg-emerald-500/25 text-emerald-200"
              : handover.valid
              ? "border-amber-400/40 bg-amber-500/20 text-amber-200"
              : "border-red-400/40 bg-red-500/20 text-red-200"
          }`}
        >
          {isReturned ? "Returned" : handover.valid ? "Active One-Time Pass" : "Invalid"}
        </span>
      </div>

      <div className="mt-5 grid gap-5 sm:grid-cols-[200px_1fr] sm:items-center">
        <div className="glass-subcard flex flex-col items-center justify-center rounded-2xl p-3">
          <div className="rounded-xl bg-white p-1.5 shadow-lg">
            <Image
              src={qrUrl}
              alt={`One-time pickup QR code for ${handover.desk}`}
              width={160}
              height={160}
              unoptimized
              className="h-40 w-40 rounded-lg"
            />
          </div>
          <span className="mt-2 text-[11px] font-semibold text-slate-300">
            HMAC-SHA256 Signed Pass
          </span>
        </div>

        <div className="space-y-3 text-sm">
          <div className="glass-subcard rounded-2xl p-3">
            <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
              <MapPin className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
              Pickup Desk
            </p>
            <p className="mt-0.5 font-bold text-white">{handover.desk}</p>
          </div>

          <div className="glass-subcard rounded-2xl p-3">
            <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
              <Clock className="h-3.5 w-3.5 text-indigo-300" aria-hidden="true" />
              QR expires in
            </p>
            <p className="mt-0.5 font-mono text-base font-bold text-white">
              {isReturned ? "Completed" : formatCountdown(secondsLeft)}
            </p>
          </div>

          <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-300">
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            One-time handover token generated
          </p>
        </div>
      </div>

      <div className="glass-subcard mt-5 rounded-2xl p-3.5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-300">Signed Handover Token</span>
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
          >
            <Copy className="h-3 w-3" aria-hidden="true" />
            {copied ? "Copied" : "Copy token"}
          </button>
        </div>
        <p className="mt-1.5 break-all font-mono text-xs text-slate-300">
          {handover.token}
        </p>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <Link
            href={`/admin/scan?token=${encodeURIComponent(handover.token)}`}
            className="inline-flex items-center justify-center rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-4 py-2.5 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] transition hover:from-amber-300 hover:to-amber-400"
          >
            Open in Admin QR Scanner →
          </Link>
          <a
            href={qrUrl}
            download="khojai-handover-qr.png"
            className="inline-flex items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2.5 text-xs font-bold text-white hover:bg-white/20"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Download QR PNG
          </a>
        </div>
        <Link
          href="/dashboard"
          className="text-sm font-semibold text-slate-300 underline-offset-4 hover:text-white hover:underline"
        >
          Back to Dashboard
        </Link>
      </div>
    </section>
  );
}
