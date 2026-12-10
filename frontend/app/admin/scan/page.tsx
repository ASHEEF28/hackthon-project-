"use client";

import { Suspense, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Camera, CheckCircle2, ImageUp, QrCode, Shield, ShieldAlert, VideoOff } from "lucide-react";
import { api, getStoredUser, setStoredAuth } from "@/lib/api";

function AdminScanContent() {
  const searchParams = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [token, setToken] = useState(initialToken);
  const [scanning, setScanning] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [scanResult, setScanResult] = useState<{
    message: string;
    match_id: string;
    status: string;
    desk: string;
    scanned_at: string;
  } | null>(null);
  const [isAdmin, setIsAdmin] = useState(false);
  const scannerRef = useRef<{ stop: () => Promise<void>; clear: () => void } | null>(null);

  useEffect(() => {
    const user = getStoredUser();
    setIsAdmin(user?.role === "admin");
    return () => {
      if (scannerRef.current) {
        void scannerRef.current.stop().catch(() => undefined);
      }
    };
  }, []);

  useEffect(() => {
    if (initialToken) setToken(initialToken);
  }, [initialToken]);

  const handleAdminDemoSignIn = async () => {
    const auth = await api.demoLogin("admin@khojai.demo");
    setStoredAuth(auth.access_token, auth.user);
    setIsAdmin(true);
    setError(null);
  };

  const redeemToken = async (rawToken: string) => {
    setError(null);
    setScanResult(null);
    setScanning(true);
    try {
      const res = await api.adminScanToken(rawToken.trim());
      setScanResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "QR validation failed");
    } finally {
      setScanning(false);
    }
  };

  const handleScan = async (e: FormEvent) => {
    e.preventDefault();
    await redeemToken(token);
  };

  const stopCamera = async () => {
    if (scannerRef.current) {
      try {
        await scannerRef.current.stop();
        scannerRef.current.clear();
      } catch {
        // ignore stop race
      }
      scannerRef.current = null;
    }
    setCameraActive(false);
  };

  const startCamera = async () => {
    setError(null);
    try {
      const { Html5Qrcode } = await import("html5-qrcode");
      const qr = new Html5Qrcode("khojai-qr-reader");
      scannerRef.current = qr;
      setCameraActive(true);
      await qr.start(
        { facingMode: "environment" },
        { fps: 10, qrbox: { width: 220, height: 220 } },
        async (decodedText) => {
          setToken(decodedText);
          await stopCamera();
          if (isAdmin) {
            await redeemToken(decodedText);
          }
        },
        () => {
          // ignore per-frame non-match
        }
      );
    } catch (err) {
      setCameraActive(false);
      setError(
        err instanceof Error
          ? `Camera scanner unavailable (${err.message}). Upload a QR PNG or paste the token below.`
          : "Camera scanner unavailable. Upload a QR PNG or paste the token below."
      );
    }
  };

  const handleQrFileUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const { Html5Qrcode } = await import("html5-qrcode");
      const qr = new Html5Qrcode("khojai-qr-file-temp");
      const decoded = await qr.scanFile(file, false);
      qr.clear();
      setToken(decoded);
      if (isAdmin) {
        await redeemToken(decoded);
      }
    } catch {
      setError("Could not decode a QR code from that image. Ensure you uploaded the handover QR PNG.");
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-amber-300">
          Security Desk Redemption
        </p>
        <h1 className="mt-1 text-3xl font-extrabold text-white">
          Admin QR Handover Scanner
        </h1>
        <p className="mt-1 text-sm text-slate-300">
          Scan live with your camera, upload a QR PNG, or paste the signed token to mark the case Returned.
        </p>
      </div>

      {!isAdmin && (
        <div className="glass-card flex flex-wrap items-center justify-between gap-3 rounded-2xl border-amber-400/35 bg-amber-500/15 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-100">
            <Shield className="h-4 w-4 text-amber-300" aria-hidden="true" />
            Admin role required to complete handover scan.
          </div>
          <button
            type="button"
            onClick={handleAdminDemoSignIn}
            className="rounded-xl bg-amber-400 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-300"
          >
            Sign in as Security Admin
          </button>
        </div>
      )}

      {/* Live Camera & QR Image File Decoder */}
      <section className="glass-card space-y-4 rounded-3xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white">Live Camera &amp; QR Image Decoder</h2>
            <p className="text-xs text-slate-300">
              Hold a handover QR code up to your webcam or select a downloaded QR PNG file.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {cameraActive ? (
              <button
                type="button"
                onClick={() => void stopCamera()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-red-400/35 bg-red-500/20 px-3.5 py-2 text-xs font-bold text-red-100 hover:bg-red-500/30"
              >
                <VideoOff className="h-4 w-4" aria-hidden="true" />
                Stop Camera
              </button>
            ) : (
              <button
                type="button"
                onClick={() => void startCamera()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-400/35 bg-indigo-500/25 px-3.5 py-2 text-xs font-bold text-indigo-100 hover:bg-indigo-500/35"
              >
                <Camera className="h-4 w-4" aria-hidden="true" />
                Start Webcam Scanner
              </button>
            )}

            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/20">
              <ImageUp className="h-4 w-4" aria-hidden="true" />
              Scan QR Image
              <input
                type="file"
                accept="image/*"
                onChange={handleQrFileUpload}
                className="sr-only"
              />
            </label>
          </div>
        </div>

        <div
          id="khojai-qr-reader"
          className={`overflow-hidden rounded-2xl border border-white/15 bg-slate-950/60 ${
            cameraActive ? "min-h-[260px]" : "hidden"
          }`}
        />
        <div id="khojai-qr-file-temp" className="hidden" />
      </section>

      <form
        onSubmit={handleScan}
        className="glass-panel space-y-4 rounded-3xl p-6"
      >
        <div>
          <label htmlFor="qr-token-input" className="block text-sm font-bold text-white">
            Decoded / Manual QR Token Payload
          </label>
          <p className="mt-0.5 text-xs text-slate-400">
            Format: <code className="font-mono text-slate-200">match_id:expires_at:hmac_signature</code>
          </p>
          <textarea
            id="qr-token-input"
            rows={3}
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Scan QR above or paste handover QR token..."
            className="glass-input mt-2 w-full rounded-2xl px-3.5 py-2.5 font-mono text-xs"
          />
        </div>

        <button
          type="submit"
          disabled={scanning || !isAdmin}
          className="inline-flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-amber-400 to-amber-500 px-5 py-3.5 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(245,158,11,0.3)] transition hover:from-amber-300 hover:to-amber-400 disabled:opacity-50"
        >
          <QrCode className="h-4 w-4" aria-hidden="true" />
          {scanning ? "Verifying HMAC Signature..." : "Confirm Handover & Mark Returned"}
        </button>
      </form>

      {error && (
        <div
          role="alert"
          className="glass-card flex items-center gap-2 rounded-2xl border-red-400/35 bg-red-500/15 p-4 text-sm font-semibold text-red-200"
        >
          <ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {scanResult && (
        <div
          role="status"
          aria-live="polite"
          className="glass-panel rounded-3xl border-emerald-400/40 bg-emerald-500/15 p-6 text-emerald-100"
        >
          <div className="flex items-center gap-2 text-lg font-extrabold text-white">
            <CheckCircle2 className="h-6 w-6 text-emerald-400" aria-hidden="true" />
            <span>Case Marked {scanResult.status.toUpperCase()}</span>
          </div>
          <p className="mt-2 text-sm text-emerald-100">{scanResult.message}</p>
          <p className="mt-2 font-mono text-xs text-emerald-200">
            Desk: {scanResult.desk} • Match: {scanResult.match_id}
          </p>
          <div className="mt-4 flex gap-3">
            <Link
              href="/admin"
              className="rounded-xl bg-emerald-400 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-300"
            >
              Return to Admin Dashboard
            </Link>
            <Link
              href="/dashboard"
              className="rounded-xl border border-white/20 bg-white/10 px-4 py-2 text-xs font-bold text-white hover:bg-white/20"
            >
              View Updated Stats
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

export default function AdminScanPage() {
  return (
    <Suspense fallback={<div className="glass-card mx-auto h-80 max-w-2xl animate-pulse rounded-3xl" />}>
      <AdminScanContent />
    </Suspense>
  );
}
