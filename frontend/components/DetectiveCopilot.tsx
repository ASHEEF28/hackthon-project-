"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Bot, Loader2, Send, Sparkles, X } from "lucide-react";
import { api } from "@/lib/api";

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  meta?: string;
}

const QUICK_PROMPTS = [
  "Did anyone find a navy backpack near Library?",
  "How does Ownership Guardian verify my item?",
  "Which found items are open right now?",
];

export default function DetectiveCopilot() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const t = window.setTimeout(() => inputRef.current?.focus(), 20);
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.clearTimeout(t);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      text: "Hi! I am KhojAI Detective powered by Gemini. Ask me about found items, active matches, pickup desks, or verification steps.",
      meta: "Grounded in public board • Zero private-clue leaks",
    },
  ]);

  const sendPrompt = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setInput("");
    setLoading(true);
    try {
      const res = await api.detectiveChat(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          meta: res.live ? `Live Gemini (${res.source})` : `Demo Fallback (${res.source})`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: err instanceof Error ? err.message : "Could not reach KhojAI backend.",
          meta: "Connection error",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void sendPrompt(input);
  };

  return (
    <div className="fixed bottom-5 right-5 z-40">
      {open ? (
        <section
          aria-label="Ask KhojAI Detective AI assistant"
          className="glass-panel flex h-[470px] w-[355px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-3xl shadow-2xl"
        >
          <div className="flex items-center justify-between border-b border-white/15 bg-white/[0.06] px-4 py-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-amber-500 text-white">
                <Bot className="h-4 w-4" aria-hidden="true" />
              </span>
              <div>
                <p className="text-sm font-bold text-white">KhojAI Detective</p>
                <p className="text-[11px] text-indigo-200">Gemini Copilot</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close KhojAI Detective chat"
              className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto p-4 text-xs">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 leading-relaxed ${
                    msg.role === "user"
                      ? "bg-amber-400 font-medium text-slate-950"
                      : "glass-subcard text-slate-100"
                  }`}
                >
                  {msg.text}
                </div>
                {msg.meta && (
                  <span className="mt-1 px-1 text-[10px] text-slate-400">{msg.meta}</span>
                )}
              </div>
            ))}
            {loading && (
              <div className="glass-subcard inline-flex items-center gap-2 rounded-2xl px-3 py-2 text-xs text-indigo-200">
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                Thinking with Gemini...
              </div>
            )}
          </div>

          <div className="border-t border-white/10 px-3 pt-2">
            <div className="flex gap-1.5 overflow-x-auto pb-2">
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => void sendPrompt(q)}
                  className="shrink-0 rounded-full border border-white/15 bg-white/[0.07] px-2.5 py-1 text-[11px] text-slate-200 hover:bg-white/15"
                >
                  {q}
                </button>
              ))}
            </div>

            <form onSubmit={handleSubmit} className="flex items-center gap-2 pb-3">
              <label htmlFor="copilot-input" className="sr-only">
                Ask KhojAI Detective
              </label>
              <input
                ref={inputRef}
                id="copilot-input"
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about lost/found items..."
                className="glass-input flex-1 rounded-xl px-3 py-2 text-xs"
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                aria-label="Send message"
                className="rounded-xl bg-gradient-to-r from-indigo-500 to-amber-500 p-2 text-white disabled:opacity-50"
              >
                <Send className="h-4 w-4" aria-hidden="true" />
              </button>
            </form>
          </div>
        </section>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="glass-panel inline-flex items-center gap-2 rounded-full border-indigo-400/40 bg-gradient-to-r from-indigo-600/80 to-amber-500/80 px-4 py-3 text-sm font-bold text-white shadow-[0_10px_30px_rgba(79,70,229,0.45)] transition hover:scale-105"
        >
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          Ask KhojAI AI
        </button>
      )}
    </div>
  );
}
