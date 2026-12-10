# KhojAI — AI-Powered Lost & Found Detective

KhojAI is built specifically for the Lost & Found Detective problem statement.

It uses:

- **Gemini (`google-genai` SDK)** for multimodal item DNA extraction, side-by-side photo comparison, semantic embedding search, match explanation, semantic ownership verification, and the interactive KhojAI Detective Copilot.
- **Google Maps** for interactive pin-drop reporting, lost/found geospatial plausibility reasoning, and nearest pickup security desk coordination.
- **A multi-agent workflow** for intake, vision analysis, matching, location scoring, verification, notification, and recovery coordination.
- **Secure one-time QR handover tokens** signed with HMAC-SHA256, featuring a live webcam & image QR scanner on the admin desk.
- **Persistent SQLite / Supabase Postgres storage** so submitted reports, matches, verifications, and QR handovers survive restarts.
- **Tests** for matching, verification, token security, report validation, SQLite persistence, and UI accessibility.
- **Accessible frosted-glass UI** with ARIA live announcements, semantic labels, skip-to-content navigation, and keyboard-friendly quizzes.

---

## Architecture Overview

```mermaid
flowchart LR
  U[Lost / Found User] -->|Photo + Pin-Drop| FE[Next.js 14 Glass UI]
  FE -->|REST + JWT| API[FastAPI Multi-Agent Backend]
  API --> IA[Intake & Vision Detective]
  IA -->|Structured JSON + Embeddings| GEM[Google Gemini API]
  API --> MM[Matchmaker & Location Intelligence]
  MM --> MAPS[Google Maps Intelligence]
  API --> OG[Ownership Guardian 2/3 Quiz]
  OG --> QR[Recovery Coordinator HMAC-QR]
  QR --> ADM[Admin Webcam QR Scan -> Returned]
  API --> DB[(SQLite / Supabase Postgres)]
```

### Judging Rubric Alignment
- **Code Quality:** Modular separation (`agents`, `services`, `schemas`, `routes`, `tests`), TypeScript interfaces, Pydantic validation.
- **Security:** `.env.example` templates with zero hardcoded secrets, HS256/Supabase JWT verification, strict `admin` role checks on `/api/admin/*` and `/api/ai/configure`, HMAC-SHA256 one-time QR handover tokens, and server-side stripping of `private_details` from public endpoints.
- **Efficiency:** SHA-256 caching for Gemini Vision, image comparisons, embeddings, and explanations; candidate category/status pre-filtering; weighted multi-modal scoring (`0.35 visual + 0.25 text/embeddings + 0.15 location + 0.10 time + 0.10 features + 0.05 category/brand`).
- **Testing:** `pytest` backend suite (`19` tests) + `vitest` frontend accessibility suite (`4` tests).
- **Accessibility:** Semantic `<fieldset>`/`<label>` forms, `aria-live="polite"` Gemini scan updates, keyboard-friendly quiz, descriptive `alt` text, and high-contrast frosted glass UI.
- **Google Services:** Gemini multimodal vision, embeddings, & chat; `@react-google-maps/api` pin-drop picker and Location Intelligence routes.

---

## Quick Start

### Option 1: Local Development (Zero-Config SQLite + Optional Live Keys)

#### 1. Backend (FastAPI)
```bash
cd backend
cp .env.example .env   # Optional: add GEMINI_API_KEY, GOOGLE_MAPS_API_KEY, SUPABASE_*
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run backend tests:
```bash
cd backend
pytest -v
```

#### 2. Frontend (Next.js 14.2.35)
```bash
cd frontend
cp .env.example .env.local   # Optional: add NEXT_PUBLIC_GOOGLE_MAPS_API_KEY, NEXT_PUBLIC_SUPABASE_*
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Click **`Connect Gemini`** in the Navbar to test and activate a live Google AI Studio `GEMINI_API_KEY` directly from the UI if you didn't put it in `backend/.env`.

Run frontend tests and build:
```bash
cd frontend
npm test
npm run build
```

### Option 2: Docker Compose
```bash
docker compose up --build
```

### Option 3: Supabase Setup (Production Persistence)
1. Create a new Supabase project and run [`supabase/schema.sql`](supabase/schema.sql) and [`supabase/seed.sql`](supabase/seed.sql).
2. Create a public storage bucket named `item-images`.
3. Set `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_ANON_KEY` in `backend/.env` and `frontend/.env.local`.

---

## 3-Minute Judge Demo Script

| Time | Action | What Judges See |
| :--- | :--- | :--- |
| 0:00 | Landing page (`/`) + Connect Gemini | Frosted Glass UI, 3D showcase cards, live `Gemini Live` badge |
| 0:20 | Report Lost (`/report/lost`) | Drag-and-drop auto Gemini Vision scan + interactive Map pin-drop + hidden clues |
| 0:50 | Report Found (`/report/found`) | Gemini extracts matching DNA & triggers live notification bell |
| 1:15 | Public Board (`/board`) | Gemini semantic search (`"bag with red car toy"`) + zero private details leaked |
| 1:30 | Match Detail (`/match/eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee`) | 91% Strong Match ring, Gemini explanation, 6-part score breakdown, Google Maps path |
| 2:00 | Verification quiz (`/verify/eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee`) | Ownership Guardian 3 hidden-clue questions (`USB drive`, `CSE 2026`, `red Hot Wheels car`) |
| 2:25 | QR handover (`/handover/...`) | Verified Owner pass, pickup desk, countdown timer, downloadable HMAC-SHA256 QR |
| 2:45 | Admin scan (`/admin/scan`) | Live webcam / QR image scan → case atomically marked `Returned` |
| 3:00 | Admin & Dashboard (`/admin`, `/dashboard`) | Updated recovery stats, campus multi-pin map, and 1-click Reset Demo Data |
