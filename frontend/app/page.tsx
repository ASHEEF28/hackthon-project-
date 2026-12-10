"use client";

import Image from "next/image";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  CheckCircle2,
  MapPin,
  QrCode,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const SHOWCASE_CARDS = [
  {
    title: "Wildcraft Backpack",
    tag: "Gemini Vision DNA",
    detail: "Navy blue • CSE 2026 OCR • Red keychain",
    img: "/demo/lost-backpack.svg",
    badge: "91% Match",
  },
  {
    title: "Google Maps Route",
    tag: "Spatial Plausibility",
    detail: "Cafeteria → Library 2F • 307m • 40 min",
    img: "/demo/found-backpack.svg",
    badge: "High Plausibility",
  },
  {
    title: "Signed QR Handover",
    tag: "Zero-Leak Verification",
    detail: "2/3 private clues passed • Library Security Desk",
    img: "/demo/found-earbuds.svg",
    badge: "One-Time Pass",
  },
];

export default function LandingPage() {
  return (
    <div className="space-y-14 pb-10">
      {/* Frosted Glass Hero Section */}
      <section className="glass-panel relative overflow-hidden rounded-[2rem] px-6 py-12 sm:px-12 sm:py-16">
        <div className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-amber-400/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-20 left-10 h-64 w-64 rounded-full bg-indigo-500/20 blur-3xl" />

        <div className="relative grid items-center gap-10 lg:grid-cols-2">
          <div>
            <div className="inline-flex flex-wrap items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3.5 py-1.5 text-xs font-bold text-amber-200 backdrop-blur-md">
              <Sparkles className="h-3.5 w-3.5 text-indigo-300" aria-hidden="true" />
              <span>Gemini 1.5 Flash + Google Maps + Multi-Agent Recovery</span>
            </div>

            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Lost &amp; Found Detective powered by{" "}
              <span className="bg-gradient-to-r from-indigo-300 via-sky-200 to-amber-300 bg-clip-text text-transparent">
                explainable AI agents
              </span>
            </h1>

            <p className="mt-4 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
              KhojAI extracts visual Item DNA with Gemini Vision, reasons about campus movement
              with Google Maps, verifies true owners using private clues, and issues signed
              one-time QR handover passes.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/report/lost"
                className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-amber-400 to-amber-500 px-6 py-3.5 text-sm font-bold text-slate-950 shadow-[0_0_26px_rgba(245,158,11,0.35)] transition hover:from-amber-300 hover:to-amber-400"
              >
                Report Lost Item
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/report/found"
                className="inline-flex items-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-6 py-3.5 text-sm font-bold text-white backdrop-blur-md transition hover:bg-white/20"
              >
                Report Found Item
              </Link>
              <Link
                href="/match/eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
                className="inline-flex items-center gap-2 rounded-2xl border border-indigo-400/35 bg-indigo-500/20 px-5 py-3.5 text-sm font-bold text-indigo-100 backdrop-blur-md transition hover:bg-indigo-500/30"
              >
                Inspect Live 91% Match
              </Link>
            </div>
          </div>

          {/* 3D Tilted Frosted Showcase Cards */}
          <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1 xl:grid-cols-3">
            {SHOWCASE_CARDS.map((card, idx) => (
              <motion.article
                key={card.title}
                initial={{ opacity: 0, y: 18 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.12 }}
                whileHover={{ y: -8, rotateX: 3, rotateY: idx % 2 === 0 ? -3 : 3 }}
                style={{ transformPerspective: 900 }}
                className="glass-card flex flex-col overflow-hidden rounded-3xl"
              >
                <div className="relative h-32 w-full overflow-hidden border-b border-white/10">
                  <Image
                    src={card.img}
                    alt={card.title}
                    fill
                    unoptimized
                    className="object-cover"
                  />
                </div>
                <div className="flex flex-1 flex-col p-4">
                  <span className="inline-block w-fit rounded-full border border-indigo-400/30 bg-indigo-500/20 px-2.5 py-0.5 text-[11px] font-bold text-indigo-200">
                    {card.tag}
                  </span>
                  <h2 className="mt-2 text-sm font-extrabold text-white">
                    {card.title}
                  </h2>
                  <p className="mt-1 text-xs text-slate-300">{card.detail}</p>
                  <span className="mt-auto pt-3 text-xs font-bold text-emerald-300">
                    {card.badge}
                  </span>
                </div>
              </motion.article>
            ))}
          </div>
        </div>
      </section>

      {/* Core Glass Pillars */}
      <section aria-label="Core capabilities" className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: Sparkles,
            title: "Gemini Vision Detective",
            desc: "Extracts category, colour, brand, OCR text, and distinctive clues from photos and descriptions with SHA-256 caching.",
          },
          {
            icon: MapPin,
            title: "Google Maps Intelligence",
            desc: "Plots lost, found, and security desk pins with distance, time gap, movement polyline, and plausibility score.",
          },
          {
            icon: ShieldCheck,
            title: "Ownership Guardian",
            desc: "Generates 3 questions from hidden details never shown on the public board. Unlocks pickup when 2/3 match.",
          },
          {
            icon: QrCode,
            title: "Signed QR Handover",
            desc: "Mints HMAC-SHA256 one-time tokens with 48-hour expiry. Admin scan marks the case Returned atomically.",
          },
        ].map((item) => (
          <div
            key={item.title}
            className="glass-card rounded-3xl p-6 transition hover:-translate-y-1 hover:border-white/25"
          >
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl border border-amber-400/30 bg-amber-500/20 text-amber-300">
              <item.icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="mt-4 text-lg font-bold text-white">{item.title}</h2>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-300">{item.desc}</p>
          </div>
        ))}
      </section>

      {/* End-to-End Walkthrough Glass Banner */}
      <section className="glass-panel rounded-3xl border-amber-400/25 bg-gradient-to-r from-indigo-950/50 via-slate-900/50 to-amber-950/35 p-8">
        <div className="flex flex-wrap items-center justify-between gap-6">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
              End-to-End Flow Ready
            </p>
            <h2 className="mt-1 text-2xl font-extrabold text-white">
              Walk through Lost → Found → Match → Verify → QR Scan
            </h2>
            <ul className="mt-3 flex flex-wrap gap-4 text-xs text-slate-300">
              <li className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Seeded Wildcraft Backpack case
              </li>
              <li className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                One-click Owner / Finder / Admin roles
              </li>
              <li className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                Zero-leak public board
              </li>
            </ul>
          </div>

          <div className="flex flex-wrap gap-3">
            <Link
              href="/login"
              className="rounded-xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow-[0_0_20px_rgba(245,158,11,0.3)] hover:from-amber-300 hover:to-amber-400"
            >
              Choose Demo Role
            </Link>
            <Link
              href="/board"
              className="rounded-xl border border-white/20 bg-white/10 px-5 py-3 text-sm font-bold text-white backdrop-blur-md hover:bg-white/20"
            >
              Browse Public Board
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
