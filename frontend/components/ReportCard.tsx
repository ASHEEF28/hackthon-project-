"use client";

import Image from "next/image";
import Link from "next/link";
import {
  Backpack,
  Glasses,
  Headphones,
  KeyRound,
  Laptop,
  Lock,
  MapPin,
  PackageSearch,
  Pencil,
  Smartphone,
  Sparkles,
  Tag,
  Trash2,
  Wallet,
  Watch,
} from "lucide-react";
import { resolveMediaUrl } from "@/lib/api";
import type { ReportItem } from "@/lib/types";

interface ReportCardProps {
  report: ReportItem;
  actionHref?: string;
  actionLabel?: string;
  onActionClick?: () => void;
  actionBusy?: boolean;
  onEdit?: (report: ReportItem) => void;
  onDelete?: (reportId: string) => void;
}

function CategoryGlyph({ category }: { category: string }) {
  const c = category.toLowerCase();
  if (c.includes("backpack") || c.includes("bag")) return <Backpack className="h-12 w-12 text-amber-300" aria-hidden="true" />;
  if (c.includes("phone") || c.includes("mobile")) return <Smartphone className="h-12 w-12 text-sky-300" aria-hidden="true" />;
  if (c.includes("earbud") || c.includes("headphone") || c.includes("airpod")) return <Headphones className="h-12 w-12 text-indigo-300" aria-hidden="true" />;
  if (c.includes("laptop") || c.includes("macbook")) return <Laptop className="h-12 w-12 text-slate-200" aria-hidden="true" />;
  if (c.includes("wallet") || c.includes("purse")) return <Wallet className="h-12 w-12 text-amber-200" aria-hidden="true" />;
  if (c.includes("key")) return <KeyRound className="h-12 w-12 text-yellow-300" aria-hidden="true" />;
  if (c.includes("watch")) return <Watch className="h-12 w-12 text-emerald-300" aria-hidden="true" />;
  if (c.includes("glass")) return <Glasses className="h-12 w-12 text-cyan-300" aria-hidden="true" />;
  return <PackageSearch className="h-12 w-12 text-indigo-200" aria-hidden="true" />;
}

export default function ReportCard({
  report,
  actionHref,
  actionLabel,
  onActionClick,
  actionBusy,
  onEdit,
  onDelete,
}: ReportCardProps) {
  const title = [report.colour, report.brand, report.category]
    .filter(Boolean)
    .join(" ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

  const altText = `${report.type === "lost" ? "Lost" : "Found"} ${title} near ${report.zone}`;
  const mediaSrc = resolveMediaUrl(report.image_url);

  return (
    <article className="glass-card group flex flex-col overflow-hidden rounded-3xl transition duration-300 hover:-translate-y-1 hover:border-white/25 hover:shadow-[0_24px_48px_-14px_rgba(0,0,0,0.65)]">
      <div className="relative h-44 w-full overflow-hidden border-b border-white/10 bg-gradient-to-br from-slate-900/90 via-indigo-950/50 to-slate-900/90">
        {mediaSrc ? (
          <Image
            src={mediaSrc}
            alt={altText}
            fill
            unoptimized
            className="object-cover transition duration-300 group-hover:scale-105"
          />
        ) : (
          <div
            role="img"
            aria-label={altText}
            className="flex h-full w-full flex-col items-center justify-center gap-2"
          >
            <CategoryGlyph category={report.category} />
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
              {report.category} • Text DNA Report
            </span>
          </div>
        )}
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-slate-950/60 via-transparent to-transparent" />
        <div className="absolute left-3 top-3 flex items-center gap-2">
          <span
            className={`rounded-full border px-2.5 py-1 text-xs font-bold uppercase tracking-wide backdrop-blur-md ${
              report.type === "lost"
                ? "border-blue-300/40 bg-blue-600/80 text-white"
                : "border-emerald-300/40 bg-emerald-600/80 text-white"
            }`}
          >
            {report.type}
          </span>
          <span className="rounded-full border border-white/20 bg-slate-950/65 px-2.5 py-1 text-xs font-semibold text-slate-100 backdrop-blur-md">
            {report.status}
          </span>
        </div>
        <span className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full border border-indigo-300/35 bg-indigo-600/80 px-2.5 py-1 text-[11px] font-semibold text-white backdrop-blur-md">
          <Sparkles className="h-3 w-3" aria-hidden="true" />
          Gemini DNA
        </span>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-lg font-bold text-white">{title || "Reported Item"}</h3>
          <div className="flex items-center gap-1">
            {onEdit && (
              <button
                type="button"
                onClick={() => onEdit(report)}
                aria-label={`Edit ${title} report`}
                className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/15 hover:text-white"
              >
                <Pencil className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
            {onDelete && (
              <button
                type="button"
                onClick={() => onDelete(report.id)}
                aria-label={`Delete ${title} report`}
                className="rounded-lg p-1.5 text-slate-300 transition hover:bg-red-500/20 hover:text-red-200"
              >
                <Trash2 className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
        <p className="mt-1 line-clamp-2 text-sm text-slate-300">
          {report.description || "Structured by Gemini Vision Detective for rapid recovery."}
        </p>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {report.ocr_text && (
            <span className="inline-flex items-center gap-1 rounded-lg border border-amber-400/30 bg-amber-500/15 px-2 py-0.5 font-mono text-xs font-semibold text-amber-200">
              OCR: {report.ocr_text}
            </span>
          )}
          {report.distinctive_features.slice(0, 3).map((feat) => (
            <span
              key={feat}
              className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-white/[0.06] px-2 py-0.5 text-xs font-medium text-slate-200"
            >
              <Tag className="h-3 w-3 text-slate-400" aria-hidden="true" />
              {feat}
            </span>
          ))}
        </div>

        <div className="mt-auto pt-4">
          <div className="flex items-center justify-between border-t border-white/10 pt-3 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1 font-medium text-slate-100">
              <MapPin className="h-3.5 w-3.5 text-amber-400" aria-hidden="true" />
              {report.zone}
            </span>
            <span className="inline-flex items-center gap-1 text-slate-300">
              <Lock className="h-3 w-3" aria-hidden="true" />
              Private clues hidden
            </span>
          </div>

          {onActionClick ? (
            <button
              type="button"
              disabled={actionBusy}
              onClick={onActionClick}
              className="mt-3 inline-flex w-full items-center justify-center rounded-xl border border-amber-400/35 bg-amber-500/20 px-4 py-2 text-sm font-semibold text-amber-100 backdrop-blur-md transition hover:bg-amber-500/30 disabled:opacity-60"
            >
              {actionBusy ? "Opening Claim..." : actionLabel || "Claim / Verify"}
            </button>
          ) : (
            actionHref && (
              <Link
                href={actionHref}
                className="mt-3 inline-flex w-full items-center justify-center rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-sm font-semibold text-white backdrop-blur-md transition hover:bg-white/20 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-400"
              >
                {actionLabel || "View Details"}
              </Link>
            )
          )}
        </div>
      </div>
    </article>
  );
}
