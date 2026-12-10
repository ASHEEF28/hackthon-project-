"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Clock, Lock, Sparkles } from "lucide-react";
import type { AgentStatus, AgentStep } from "@/lib/types";

const statusStyles: Record<AgentStatus, string> = {
  completed: "bg-emerald-400/15 text-emerald-200 border-emerald-400/35 shadow-[0_0_16px_rgba(16,185,129,0.2)]",
  running: "bg-amber-400/15 text-amber-200 border-amber-400/40 shadow-[0_0_16px_rgba(245,158,11,0.22)]",
  waiting: "bg-sky-400/15 text-sky-200 border-sky-400/35",
  locked: "bg-white/5 text-slate-400 border-white/10",
};

const statusBadgeText: Record<AgentStatus, string> = {
  completed: "Completed",
  running: "Active",
  waiting: "Waiting",
  locked: "Locked",
};

function StatusIcon({ status }: { status: AgentStatus }) {
  if (status === "completed") return <CheckCircle2 className="h-4 w-4 text-emerald-300" aria-hidden="true" />;
  if (status === "running") return <Sparkles className="h-4 w-4 text-amber-300" aria-hidden="true" />;
  if (status === "waiting") return <Clock className="h-4 w-4 text-sky-300" aria-hidden="true" />;
  return <Lock className="h-4 w-4 text-slate-400" aria-hidden="true" />;
}

export default function AgentTimeline({ steps }: { steps: AgentStep[] }) {
  return (
    <section
      aria-label="AI agent workflow"
      className="glass-card rounded-3xl p-6"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
            Multi-Agent Collaboration
          </p>
          <h2 className="text-xl font-bold text-white">
            KhojAI multi-agent recovery pipeline
          </h2>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-indigo-400/30 bg-indigo-500/20 px-3 py-1 text-xs font-semibold text-indigo-200 backdrop-blur-md">
          <Sparkles className="h-3.5 w-3.5 text-indigo-300" aria-hidden="true" />
          Powered by Gemini 1.5 Flash
        </span>
      </div>

      <ol className="space-y-3">
        {steps.map((step, index) => (
          <motion.li
            key={step.name}
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.08 }}
            className="glass-subcard flex items-start justify-between gap-4 rounded-2xl p-4"
          >
            <div className="flex items-start gap-3.5">
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border text-sm font-bold ${statusStyles[step.status]}`}
                aria-hidden="true"
              >
                {index + 1}
              </div>

              <div>
                <h3 className="font-semibold text-white">{step.name}</h3>
                <p className="text-sm text-slate-300">{step.description}</p>
              </div>
            </div>

            <span
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold backdrop-blur-md ${statusStyles[step.status]}`}
            >
              <StatusIcon status={step.status} />
              {statusBadgeText[step.status]}
            </span>
          </motion.li>
        ))}
      </ol>
    </section>
  );
}
