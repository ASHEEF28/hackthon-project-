import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axe from "axe-core";
import { describe, expect, it, vi } from "vitest";
import AgentTimeline from "@/components/AgentTimeline";
import GoogleMapView from "@/components/GoogleMapView";
import MatchScoreRing from "@/components/MatchScoreRing";
import QRCard from "@/components/QRCard";
import ReportCard from "@/components/ReportCard";
import ReportForm from "@/components/ReportForm";
import ScanAnimation from "@/components/ScanAnimation";
import VerificationQuiz from "@/components/VerificationQuiz";

async function expectNoAxeViolations(container: HTMLElement) {
  const results = await axe.run(container, {
    rules: {
      "color-contrast": { enabled: false }, // jsdom does not compute Tailwind backdrop-filter styles
    },
  });
  expect(results.violations).toEqual([]);
}

describe("KhojAI Accessibility & Core UI Components", () => {
  it("renders ARIA live status region for Gemini Vision Detective scan with zero axe violations", async () => {
    const { container } = render(
      <ScanAnimation
        scanning={false}
        analysis={{
          category: "backpack",
          colour: "navy blue",
          brand: "Wildcraft",
          ocr_text: "CSE 2026",
          distinctive_features: ["red keychain", "torn left strap"],
          confidence: 0.91,
          source: "gemini-3.5-flash-lite",
        }}
      />
    );

    const statusRegion = screen.getByRole("status");
    expect(statusRegion).toHaveAttribute("aria-live", "polite");
    expect(screen.getByText(/Category detected/i)).toBeInTheDocument();
    expect(screen.getByText(/91% Confidence/i)).toBeInTheDocument();
    await expectNoAxeViolations(container);
  });

  it("renders descriptive alt text, category fallback, and zero axe violations on ReportCard", async () => {
    const { container } = render(
      <ReportCard
        report={{
          id: "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
          user_id: "11111111-1111-1111-1111-111111111111",
          type: "found",
          category: "backpack",
          colour: "navy blue",
          brand: "Wildcraft",
          ocr_text: "CSE 2026",
          distinctive_features: ["red keychain"],
          description: "Found near Library 2F",
          image_url: "/demo/found-backpack.svg",
          zone: "Library 2F",
          event_time: "2026-12-10T14:10:00Z",
          status: "matched",
          gemini_analysis: {},
        }}
      />
    );

    const img = screen.getByRole("img");
    expect(img).toHaveAttribute("alt", expect.stringContaining("Found"));
    expect(img).toHaveAttribute("alt", expect.stringContaining("Library 2F"));
    expect(screen.getByText(/Private clues hidden/i)).toBeInTheDocument();
    await expectNoAxeViolations(container);
  });

  it("supports full keyboard interaction and semantic labels on VerificationQuiz", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    const { container } = render(
      <VerificationQuiz
        questions={[
          { index: 0, question: "What item was inside the inner zip?" },
          { index: 1, question: "What sticker/text was visible on the bag?" },
          { index: 2, question: "What type of keychain was attached?" },
        ]}
        requiredScore={2}
        attempts={0}
        submitting={false}
        result={null}
        onSubmit={onSubmit}
      />
    );

    const q1 = screen.getByLabelText(/Question 1: What item was inside the inner zip\?/i);
    const q2 = screen.getByLabelText(/Question 2: What sticker\/text was visible on the bag\?/i);
    const q3 = screen.getByLabelText(/Question 3: What type of keychain was attached\?/i);

    await user.type(q1, "USB drive");
    await user.type(q2, "CSE 2026");
    await user.type(q3, "red Hot Wheels car");

    await user.click(screen.getByRole("button", { name: /Verify Ownership/i }));

    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit).toHaveBeenCalledWith([
      { index: 0, answer: "USB drive" },
      { index: 1, answer: "CSE 2026" },
      { index: 2, answer: "red Hot Wheels car" },
    ]);
    await expectNoAxeViolations(container);
  });

  it("passes axe checks on AgentTimeline, MatchScoreRing, and ReportForm", async () => {
    const { container } = render(
      <main>
        <MatchScoreRing score={91} label="Strong match" />
        <ReportForm reportType="lost" />
      </main>
    );

    expect(screen.getByRole("region", { name: /AI agent workflow/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/Location \/ Area Name/i)).toBeInTheDocument();
    await expectNoAxeViolations(container);

    const standalone = render(
      <AgentTimeline
        steps={[
          { name: "Intake Agent", description: "Parsed metadata", status: "completed" },
          { name: "Gemini Vision Detective", description: "Created Item DNA", status: "completed" },
          { name: "Ownership Guardian", description: "Waiting for owner", status: "waiting" },
        ]}
      />
    );
    await expectNoAxeViolations(standalone.container);
  });

  it("supports interactive pin-drop picking on GoogleMapView and QR download on QRCard", async () => {
    const onPick = vi.fn();
    const { container } = render(
      <div>
        <GoogleMapView
          pickerMode
          pickedPoint={{ lat: 17.44, lng: 78.35 }}
          onPickLocation={onPick}
        />
        <QRCard
          handover={{
            id: "h-1",
            match_id: "m-1",
            token: "m-1:1900000000:sig",
            desk: "Library Security Desk",
            expires_at: "2026-12-12T12:00:00Z",
            expires_in_seconds: 172800,
            valid: true,
            match_status: "verified",
            item_summary: "Navy Blue Wildcraft Backpack",
            qr_image_url: "/api/handover/m-1:1900000000:sig/qr.png",
          }}
        />
      </div>
    );

    const svgMap = screen.getByRole("img", { name: /Interactive campus map/i });
    fireEvent.click(svgMap);
    expect(onPick).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("link", { name: /Download QR PNG/i })).toBeInTheDocument();
    expect(screen.getByText("Library Security Desk")).toBeInTheDocument();
    await expectNoAxeViolations(container);
  });
});
