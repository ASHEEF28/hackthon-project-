"use client";

import { Lock, Plus, Sparkles, Trash2 } from "lucide-react";

export interface PrivateClueRow {
  label: string;
  value: string;
}

interface PrivateCluesEditorProps {
  clues: PrivateClueRow[];
  clueTips: string[];
  suggestingClues: boolean;
  onSuggestClues: () => void;
  onChangeClues: (next: PrivateClueRow[]) => void;
}

export default function PrivateCluesEditor({
  clues,
  clueTips,
  suggestingClues,
  onSuggestClues,
  onChangeClues,
}: PrivateCluesEditorProps) {
  return (
    <fieldset className="rounded-2xl border border-amber-400/30 bg-amber-500/10 p-4 backdrop-blur-md">
      <legend className="flex items-center gap-1.5 px-1.5 text-sm font-bold text-amber-200">
        <Lock className="h-4 w-4 text-amber-300" aria-hidden="true" />
        Hidden Verification Clues (Never shown on Public Board)
      </legend>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-amber-100">
          Add secret details only the real owner knows (e.g. lockscreen photo, contents, engraving).
        </p>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onSuggestClues}
            disabled={suggestingClues}
            className="inline-flex items-center gap-1 rounded-xl border border-amber-300/35 bg-amber-400/20 px-3 py-1.5 text-[11px] font-bold text-amber-100 hover:bg-amber-400/30 disabled:opacity-60"
          >
            <Sparkles className="h-3 w-3" aria-hidden="true" />
            {suggestingClues ? "Suggesting..." : "Suggest Clues with Gemini"}
          </button>
          <button
            type="button"
            onClick={() => onChangeClues([...clues, { label: "", value: "" }])}
            className="inline-flex items-center gap-1 rounded-xl border border-white/20 bg-white/10 px-2.5 py-1.5 text-[11px] font-bold text-white hover:bg-white/20"
          >
            <Plus className="h-3 w-3" aria-hidden="true" />
            Add Clue
          </button>
        </div>
      </div>

      {clueTips.length > 0 && (
        <ul className="mb-3 space-y-1 text-[11px] text-amber-100">
          {clueTips.map((tip) => (
            <li key={tip}>• {tip}</li>
          ))}
        </ul>
      )}

      <div className="space-y-2.5">
        {clues.map((row, idx) => (
          <div key={idx} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <input
              type="text"
              aria-label={`Private clue ${idx + 1} label`}
              value={row.label}
              onChange={(e) =>
                onChangeClues(clues.map((c, i) => (i === idx ? { ...c, label: e.target.value } : c)))
              }
              placeholder="Clue question / attribute (e.g. Lockscreen)"
              className="glass-input rounded-xl px-3 py-2 text-xs"
            />
            <input
              type="text"
              aria-label={`Private clue ${idx + 1} secret answer`}
              value={row.value}
              onChange={(e) =>
                onChangeClues(clues.map((c, i) => (i === idx ? { ...c, value: e.target.value } : c)))
              }
              placeholder="Secret answer (e.g. Golden Retriever)"
              className="glass-input rounded-xl px-3 py-2 text-xs"
            />
            {clues.length > 1 && (
              <button
                type="button"
                onClick={() => onChangeClues(clues.filter((_, i) => i !== idx))}
                aria-label={`Remove clue ${idx + 1}`}
                className="rounded-xl border border-white/15 bg-white/10 px-2.5 py-2 text-slate-200 hover:bg-red-500/20 hover:text-red-200"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
        ))}
      </div>
    </fieldset>
  );
}
