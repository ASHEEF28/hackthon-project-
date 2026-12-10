import type { Metadata } from "next";
import DetectiveCopilot from "@/components/DetectiveCopilot";
import MotionProvider from "@/components/MotionProvider";
import Navbar from "@/components/Navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "KhojAI — AI-Powered Lost & Found Detective",
  description:
    "Gemini Vision item DNA extraction, multi-agent matching, Google Maps spatial plausibility, ownership verification, and signed QR handovers.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="relative min-h-screen bg-[#060913] text-slate-100 antialiased selection:bg-amber-400/30 selection:text-amber-100">
        {/* Atmospheric Glassmorphism Backdrop */}
        <div
          aria-hidden="true"
          className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
        >
          <div className="absolute -left-32 -top-40 h-[34rem] w-[34rem] rounded-full bg-indigo-600/25 blur-[130px]" />
          <div className="absolute right-[-10%] top-[10%] h-[28rem] w-[28rem] rounded-full bg-amber-500/20 blur-[130px]" />
          <div className="absolute bottom-[-12%] left-[25%] h-[30rem] w-[30rem] rounded-full bg-emerald-500/15 blur-[140px]" />
          <div className="absolute right-[20%] top-[55%] h-[22rem] w-[22rem] rounded-full bg-cyan-500/15 blur-[120px]" />
          <div
            className="absolute inset-0 opacity-[0.14]"
            style={{
              backgroundImage:
                "radial-gradient(rgba(255,255,255,0.18) 1px, transparent 1px)",
              backgroundSize: "28px 28px",
            }}
          />
        </div>

        <a href="#main-content" className="sr-only sr-only-focusable">
          Skip to main content
        </a>
        <MotionProvider>
          <Navbar />
          <main id="main-content" className="relative mx-auto max-w-7xl px-4 pb-16 pt-6 sm:px-6">
            {children}
          </main>
          <DetectiveCopilot />
        </MotionProvider>
      </body>
    </html>
  );
}
