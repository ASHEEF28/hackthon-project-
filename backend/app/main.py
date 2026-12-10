from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.routes import admin, ai, auth, handover, matches, notifications, reports, verification, vision

app = FastAPI(
    title="KhojAI API",
    description="Gemini-powered multi-agent lost-and-found recovery engine with Google Maps intelligence and signed QR handovers.",
    version="1.0.0",
)

allowed_origins = list(
    {
        settings.FRONTEND_URL.rstrip("/"),
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    }
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=30, window_seconds=60)

uploads_path = Path(settings.STORAGE_DIR)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

app.include_router(auth.router)
app.include_router(ai.router)
app.include_router(vision.router)
app.include_router(reports.router)
app.include_router(matches.router)
app.include_router(verification.router)
app.include_router(handover.router)
app.include_router(admin.router)
app.include_router(notifications.router)


@app.get("/api/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "service": "khojai-backend",
        "supabase_configured": settings.is_supabase_configured,
        "gemini_configured": settings.is_gemini_configured,
        "maps_configured": settings.is_maps_configured,
    }
