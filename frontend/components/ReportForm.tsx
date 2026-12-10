"use client";

import { useState, type ChangeEvent, type DragEvent, type FormEvent } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { AlertTriangle } from "lucide-react";
import AgentTimeline from "@/components/AgentTimeline";
import LocationPickerBox from "@/components/report/LocationPickerBox";
import PhotoScannerBox, { type SampleDemoPreset } from "@/components/report/PhotoScannerBox";
import PrivateCluesEditor, { type PrivateClueRow } from "@/components/report/PrivateCluesEditor";
import ScanAnimation from "@/components/ScanAnimation";
import { api, getStoredUser } from "@/lib/api";
import type { AgentStep, MatchSummary, VisionAnalysis } from "@/lib/types";
import { CAMPUS_ZONES } from "@/lib/utils";

interface ReportFormProps {
  reportType: "lost" | "found";
}

function getLocalDatetimeString(): string {
  const now = new Date();
  const offsetMs = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offsetMs).toISOString().slice(0, 16);
}

const SAMPLE_DEMOS: SampleDemoPreset[] = [
  {
    label: "Sample: Wildcraft Backpack",
    category: "backpack",
    colour: "navy blue",
    brand: "Wildcraft",
    ocr: "CSE 2026",
    features: "red keychain, torn left strap, front zipper pocket",
    desc: "Navy blue Wildcraft backpack with red keychain, CSE 2026 sticker, and torn left strap.",
    img: "/demo/lost-backpack.svg",
    clues: [
      { label: "inner_zip_item", value: "USB drive" },
      { label: "sticker", value: "CSE 2026" },
      { label: "keychain", value: "red Hot Wheels car" },
    ],
  },
  {
    label: "Sample: Sony Headphones",
    category: "headphones",
    colour: "matte black",
    brand: "Sony",
    ocr: "WH-1000XM5",
    features: "tiny scratch on left earcup, braided aux cable in pouch",
    desc: "Matte black Sony WH-1000XM5 wireless headphones in grey fabric carrying case.",
    img: "",
    clues: [
      { label: "bluetooth_device_name", value: "Riya XM5" },
      { label: "pouch_item", value: "airplane adapter" },
      { label: "scratch_side", value: "left earcup" },
    ],
  },
];

export default function ReportForm({ reportType }: ReportFormProps) {
  const isLost = reportType === "lost";
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [colour, setColour] = useState("");
  const [brand, setBrand] = useState("");
  const [ocrText, setOcrText] = useState("");
  const [featuresRaw, setFeaturesRaw] = useState("");
  const [zone, setZone] = useState("");
  const [lat, setLat] = useState("17.4408");
  const [lng, setLng] = useState("78.3505");
  const [eventTime, setEventTime] = useState(() => getLocalDatetimeString());

  const [clues, setClues] = useState<PrivateClueRow[]>([
    { label: "Hidden compartment / inner detail", value: "" },
    { label: "Unique sticker, engraving, or wallpaper", value: "" },
    { label: "Secret accessory or serial number", value: "" },
  ]);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [sampleImageUrl, setSampleImageUrl] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [suggestingClues, setSuggestingClues] = useState(false);
  const [clueTips, setClueTips] = useState<string[]>([]);
  const [analysis, setAnalysis] = useState<VisionAnalysis | null>(null);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const [duplicateWarning, setDuplicateWarning] = useState<string | null>(null);
  const [createdMatches, setCreatedMatches] = useState<MatchSummary[]>([]);
  const [timeline, setTimeline] = useState<AgentStep[]>([]);
  const [submittedId, setSubmittedId] = useState<string | null>(null);

  const runGeminiScan = async (descText: string, fileToScan?: File | null) => {
    setError(null);
    setScanning(true);
    try {
      const result = await api.analyseVision(descText, fileToScan);
      setAnalysis(result);
      if (result.category && (!category || fileToScan)) setCategory(result.category);
      if (result.colour) setColour(result.colour);
      if (result.brand) setBrand(result.brand);
      if (result.ocr_text) setOcrText(result.ocr_text);
      if (result.distinctive_features?.length) {
        setFeaturesRaw(result.distinctive_features.join(", "));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gemini scan failed");
    } finally {
      setScanning(false);
    }
  };

  const applyUploadedFile = (file: File | null) => {
    setSelectedFile(file);
    setSampleImageUrl(null);
    if (file) {
      setPreviewUrl(URL.createObjectURL(file));
      void runGeminiScan(description, file);
    }
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    applyUploadedFile(e.target.files?.[0] || null);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files?.[0] || null;
    if (dropped) applyUploadedFile(dropped);
  };

  const handleSampleDemo = async (sample: SampleDemoPreset) => {
    setDescription(sample.desc);
    setCategory(sample.category);
    setColour(sample.colour);
    setBrand(sample.brand);
    setOcrText(sample.ocr);
    setFeaturesRaw(sample.features);
    setZone(isLost ? "Cafeteria" : "Library 2F");
    setLat(isLost ? "17.4400" : "17.4420");
    setLng(isLost ? "78.3500" : "78.3520");
    setClues(sample.clues);
    setPreviewUrl(sample.img || null);
    setSampleImageUrl(sample.img || null);
    setSelectedFile(null);
    await runGeminiScan(sample.desc, null);
  };

  const handleZoneChange = (newZone: string) => {
    setZone(newZone);
    const preset = CAMPUS_ZONES.find((z) => z.name.toLowerCase() === newZone.trim().toLowerCase());
    if (preset) {
      setLat(preset.lat.toFixed(4));
      setLng(preset.lng.toFixed(4));
    }
  };

  const handleSuggestClues = async () => {
    setSuggestingClues(true);
    try {
      const suggestion = await api.suggestClues(category || "personal item", description);
      setClues([
        { label: "Hidden compartment / detail", value: suggestion.inner_zip_item || "" },
        { label: "Sticker / text / engraving", value: suggestion.sticker || "" },
        { label: "Accessory / personal mark", value: suggestion.keychain || "" },
      ]);
      setClueTips(suggestion.tips || []);
    } catch {
      // keep existing clues
    } finally {
      setSuggestingClues(false);
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNeedsSignIn(false);
    setDuplicateWarning(null);

    if (!getStoredUser()) {
      setNeedsSignIn(true);
      setError("Please sign in or create an account before submitting so matches stay linked to you.");
      return;
    }

    setSubmitting(true);
    try {
      const isoTime = eventTime.endsWith("Z") ? eventTime : new Date(eventTime).toISOString();
      const privateDetails: Record<string, string> = {};
      clues.forEach((row) => {
        if (row.label.trim() && row.value.trim()) {
          privateDetails[row.label.trim()] = row.value.trim();
        }
      });

      const resp = await api.createReport({
        type: reportType,
        category: category.trim(),
        colour: colour.trim() || undefined,
        brand: brand.trim() || undefined,
        ocr_text: ocrText.trim() || undefined,
        distinctive_features: featuresRaw.split(",").map((s) => s.trim()).filter(Boolean),
        description: description.trim(),
        image_url: analysis?.image_url || sampleImageUrl || null,
        zone: zone.trim(),
        lat: parseFloat(lat),
        lng: parseFloat(lng),
        event_time: isoTime,
        private_details: privateDetails,
        gemini_analysis: (analysis as unknown as Record<string, unknown>) || {},
      });

      setSubmittedId(resp.report.id);
      setCreatedMatches(resp.matches);
      setTimeline(resp.agent_timeline);
      setDuplicateWarning(resp.duplicate_warning || null);
      window.dispatchEvent(new Event("khojai-reports-changed"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit report");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <span
          className={`inline-block rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wider backdrop-blur-md ${
            isLost
              ? "border-blue-400/35 bg-blue-500/20 text-blue-200"
              : "border-emerald-400/35 bg-emerald-500/20 text-emerald-200"
          }`}
        >
          {isLost ? "Report Lost Item" : "Report Found Item"}
        </span>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-white">
          {isLost ? "Report any lost item" : "Report any found item"}
        </h1>
        <p className="mt-1 text-sm text-slate-200">
          Describe your item or drop a photo for Gemini Vision analysis, mark the location, and add private clues.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
        <form
          onSubmit={handleSubmit}
          className="glass-panel space-y-6 rounded-3xl p-6"
          aria-label={isLost ? "Lost item report form" : "Found item report form"}
        >
          <PhotoScannerBox
            dragging={dragging}
            scanning={scanning}
            previewUrl={previewUrl}
            canScan={Boolean(selectedFile || description.trim())}
            samples={SAMPLE_DEMOS}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onFileChange={handleFileChange}
            onManualScan={() => void runGeminiScan(description, selectedFile)}
            onSelectSample={(s) => void handleSampleDemo(s)}
          />

          <ScanAnimation scanning={scanning} analysis={analysis} />

          <div>
            <label htmlFor="report-description" className="block text-sm font-bold text-slate-100">
              Item Description
            </label>
            <textarea
              id="report-description"
              rows={3}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={
                isLost
                  ? "Describe what you lost (e.g. Black Sony WH-1000XM5 headphones in a grey pouch)"
                  : "Describe what you found (e.g. Silver Dell XPS laptop charger with velcro strap)"
              }
              className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="report-category" className="block text-sm font-bold text-slate-100">
                Category
              </label>
              <input
                id="report-category"
                type="text"
                required
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                placeholder="e.g. phone, wallet, keys, laptop"
                className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="report-colour" className="block text-sm font-bold text-slate-100">
                Primary Colour
              </label>
              <input
                id="report-colour"
                type="text"
                value={colour}
                onChange={(e) => setColour(e.target.value)}
                placeholder="e.g. matte black, silver, red"
                className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="report-brand" className="block text-sm font-bold text-slate-100">
                Brand (Optional)
              </label>
              <input
                id="report-brand"
                type="text"
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                placeholder="e.g. Apple, Samsung, Sony"
                className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="report-ocr" className="block text-sm font-bold text-slate-100">
                Visible Text / Model / Tag (Optional)
              </label>
              <input
                id="report-ocr"
                type="text"
                value={ocrText}
                onChange={(e) => setOcrText(e.target.value)}
                placeholder="e.g. sticker text, model number"
                className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label htmlFor="report-features" className="block text-sm font-bold text-slate-100">
              Distinctive Visible Clues (comma separated)
            </label>
            <input
              id="report-features"
              type="text"
              value={featuresRaw}
              onChange={(e) => setFeaturesRaw(e.target.value)}
              placeholder="e.g. cracked corner, blue lanyard, sticker on lid"
              className="glass-input mt-1.5 w-full rounded-xl px-3.5 py-2.5 text-sm"
            />
          </div>

          <LocationPickerBox
            zone={zone}
            lat={lat}
            lng={lng}
            eventTime={eventTime}
            onZoneChange={handleZoneChange}
            onLatChange={setLat}
            onLngChange={setLng}
            onTimeChange={setEventTime}
            onPlacePicked={(pickedZone, pLat, pLng) => {
              setZone(pickedZone);
              setLat(pLat.toFixed(4));
              setLng(pLng.toFixed(4));
            }}
          />

          <PrivateCluesEditor
            clues={clues}
            clueTips={clueTips}
            suggestingClues={suggestingClues}
            onSuggestClues={() => void handleSuggestClues()}
            onChangeClues={setClues}
          />

          {error && (
            <div role="alert" className="space-y-2 rounded-2xl border border-red-400/35 bg-red-500/15 p-3.5 text-sm font-semibold text-red-200">
              <p>{error}</p>
              {needsSignIn && (
                <Link
                  href="/login"
                  className="inline-block rounded-xl bg-amber-400 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-300"
                >
                  Sign In or Create Free Account →
                </Link>
              )}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-2xl bg-gradient-to-r from-amber-400 to-amber-500 px-6 py-3.5 text-sm font-bold text-slate-950 shadow-[0_0_24px_rgba(245,158,11,0.3)] transition hover:from-amber-300 hover:to-amber-400 disabled:opacity-60"
          >
            {submitting
              ? "Running Multi-Agent Intake & Matchmaker..."
              : `Submit ${isLost ? "Lost" : "Found"} Report & Search for Matches`}
          </button>
        </form>

        <div className="space-y-6">
          {duplicateWarning && (
            <div role="status" className="glass-card flex items-start gap-2.5 rounded-2xl border-amber-400/35 bg-amber-500/15 p-4 text-xs font-semibold text-amber-100">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
              <span>{duplicateWarning}</span>
            </div>
          )}

          {timeline.length > 0 ? (
            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
              <div className="glass-card rounded-3xl border-emerald-400/35 bg-emerald-500/10 p-5">
                <p className="text-xs font-bold uppercase tracking-wider text-emerald-300">
                  Report Logged ({submittedId?.slice(0, 8)})
                </p>
                <h2 className="mt-1 text-xl font-bold text-white">
                  {createdMatches.length > 0
                    ? `${createdMatches.length} Candidate Match Found!`
                    : "Report saved to KhojAI live index"}
                </h2>
                {createdMatches.map((m) => (
                  <div
                    key={m.id}
                    className="glass-subcard mt-3 flex items-center justify-between gap-3 rounded-2xl p-3.5"
                  >
                    <div>
                      <p className="text-sm font-extrabold text-white">{Math.round(m.score)}% Match</p>
                      <p className="line-clamp-2 text-xs text-slate-200">{m.explanation}</p>
                    </div>
                    <Link
                      href={`/match/${m.id}`}
                      className="shrink-0 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-bold text-slate-950 hover:bg-amber-300"
                    >
                      Inspect Match →
                    </Link>
                  </div>
                ))}
                <div className="mt-4 flex flex-wrap gap-2">
                  <Link href="/board" className="rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/20">
                    View on Public Board
                  </Link>
                  <Link href="/dashboard" className="rounded-xl border border-white/20 bg-white/10 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/20">
                    My Dashboard
                  </Link>
                </div>
              </div>
              <AgentTimeline steps={timeline} />
            </motion.div>
          ) : (
            <AgentTimeline
              steps={[
                { name: "Intake Agent", description: "Validates item attributes and resolves coordinates.", status: "running" },
                { name: "Gemini Vision Detective", description: "Extracts category, colour, brand, OCR text, and Item DNA.", status: analysis ? "completed" : "waiting" },
                { name: "Matchmaker Agent", description: "Pre-filters database and calculates multi-modal similarity.", status: "locked" },
                { name: "Location Intelligence", description: "Evaluates distance, time gap, and nearest pickup desk.", status: "locked" },
                { name: "Ownership Guardian", description: "Protects hidden details until claimant proves ownership.", status: "locked" },
                { name: "Recovery Coordinator", description: "Generates one-time signed QR pass upon verification.", status: "locked" },
              ]}
            />
          )}
        </div>
      </div>
    </div>
  );
}
