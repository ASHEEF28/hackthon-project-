"use client";

import type { ChangeEvent, DragEvent } from "react";
import Image from "next/image";
import { Camera, Sparkles, UploadCloud } from "lucide-react";

export interface SampleDemoPreset {
  label: string;
  category: string;
  colour: string;
  brand: string;
  ocr: string;
  features: string;
  desc: string;
  img: string;
  clues: Array<{ label: string; value: string }>;
}

interface PhotoScannerBoxProps {
  dragging: boolean;
  scanning: boolean;
  previewUrl: string | null;
  canScan: boolean;
  samples: SampleDemoPreset[];
  onDragOver: (e: DragEvent<HTMLDivElement>) => void;
  onDragLeave: () => void;
  onDrop: (e: DragEvent<HTMLDivElement>) => void;
  onFileChange: (e: ChangeEvent<HTMLInputElement>) => void;
  onManualScan: () => void;
  onSelectSample: (sample: SampleDemoPreset) => void;
}

export default function PhotoScannerBox({
  dragging,
  scanning,
  previewUrl,
  canScan,
  samples,
  onDragOver,
  onDragLeave,
  onDrop,
  onFileChange,
  onManualScan,
  onSelectSample,
}: PhotoScannerBoxProps) {
  return (
    <div
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      className={`rounded-2xl border border-dashed p-5 backdrop-blur-md transition ${
        dragging ? "border-amber-400 bg-amber-500/15" : "border-indigo-400/40 bg-indigo-500/10"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <label
            htmlFor="item-photo-upload"
            className="flex items-center gap-2 text-sm font-bold text-white"
          >
            <Camera className="h-4 w-4 text-indigo-300" aria-hidden="true" />
            Item Photo (Auto-Scans with Gemini Vision)
          </label>
          <p className="mt-0.5 text-xs text-slate-200">
            Upload any PNG, JPG, or WEBP photo — or describe your item below and click Extract with Gemini.
          </p>
        </div>
        <button
          type="button"
          onClick={onManualScan}
          disabled={scanning || !canScan}
          className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-indigo-500 to-indigo-600 px-4 py-2 text-xs font-bold text-white shadow-[0_0_20px_rgba(99,102,241,0.4)] transition hover:from-indigo-400 hover:to-indigo-500 disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          {scanning ? "Analysing..." : "Extract Clues with Gemini"}
        </button>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2">
          <UploadCloud className="h-5 w-5 text-indigo-300" aria-hidden="true" />
          <input
            id="item-photo-upload"
            type="file"
            accept="image/*"
            onChange={onFileChange}
            className="block w-full max-w-xs text-xs text-slate-200 file:mr-3 file:rounded-lg file:border file:border-white/20 file:bg-white/10 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-white hover:file:bg-white/20"
          />
        </div>
        {previewUrl && (
          <Image
            src={previewUrl}
            alt="Uploaded item preview for Gemini Vision Detective"
            width={96}
            height={64}
            unoptimized
            className="h-16 w-24 rounded-xl border border-white/20 object-cover"
          />
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-white/10 pt-3">
        <span className="text-[11px] font-semibold text-slate-300">Optional quick demo fill:</span>
        {samples.map((sample) => (
          <button
            key={sample.label}
            type="button"
            onClick={() => onSelectSample(sample)}
            className="rounded-full border border-white/15 bg-white/[0.08] px-2.5 py-1 text-[11px] font-semibold text-slate-100 hover:bg-white/20"
          >
            {sample.label}
          </button>
        ))}
      </div>
    </div>
  );
}
