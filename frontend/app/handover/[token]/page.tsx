"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import QRCard from "@/components/QRCard";
import { api } from "@/lib/api";
import type { HandoverStatus } from "@/lib/types";

export default function HandoverTokenPage() {
  const params = useParams<{ token: string }>();
  const rawToken = decodeURIComponent(params.token || "");
  const [handover, setHandover] = useState<HandoverStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!rawToken) return;
    setLoading(true);
    api
      .getHandoverStatus(rawToken)
      .then((data) => setHandover(data))
      .catch((err) => setError(err instanceof Error ? err.message : "Invalid handover token"))
      .finally(() => setLoading(false));
  }, [rawToken]);

  if (loading) {
    return <div className="glass-card mx-auto h-96 max-w-xl animate-pulse rounded-3xl" />;
  }

  if (error || !handover) {
    return (
      <div role="alert" className="glass-panel mx-auto max-w-xl rounded-3xl border-red-400/35 bg-red-500/15 p-6 text-red-200">
        {error || "Handover pass not found."}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="text-center">
        <p className="text-xs font-bold uppercase tracking-wider text-emerald-300">
          Recovery Coordinator
        </p>
        <h1 className="mt-1 text-3xl font-extrabold text-white">
          Secure QR Handover Pass
        </h1>
        <p className="mt-1 text-sm text-slate-300">
          Present this one-time pass at the designated security desk to collect your item.
        </p>
      </div>

      <QRCard handover={handover} />
    </div>
  );
}
