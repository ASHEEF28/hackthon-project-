from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile

from app.agents.vision_detective import VisionDetectiveAgent
from app.schemas.reports import VisionAnalysisResult
from app.services.storage_service import StorageService

router = APIRouter(prefix="/api/vision", tags=["vision"])


class VisionAnalyseResponse(VisionAnalysisResult):
    image_url: Optional[str] = None


@router.post("/analyse", response_model=VisionAnalyseResponse)
async def analyse_item(
    description: str = Form(default=""),
    file: Optional[UploadFile] = File(default=None),
) -> VisionAnalyseResponse:
    """Run Gemini Vision Detective on an uploaded photo and/or text description."""
    image_bytes: Optional[bytes] = None
    mime_type = "image/jpeg"
    image_url: Optional[str] = None

    if file is not None:
        image_bytes = await file.read()
        if image_bytes:
            mime_type = file.content_type or "image/jpeg"
            storage = StorageService()
            image_url = storage.save_image(
                image_bytes,
                file.filename or "item.jpg",
                mime_type,
            )

    agent = VisionDetectiveAgent()
    result = agent.analyse(
        description=description,
        image_bytes=image_bytes,
        mime_type=mime_type,
    )

    return VisionAnalyseResponse(
        category=str(result.get("category") or "personal item"),
        colour=result.get("colour"),
        brand=result.get("brand"),
        ocr_text=result.get("ocr_text"),
        distinctive_features=list(result.get("distinctive_features") or []),
        confidence=float(result.get("confidence") or 0.85),
        cached=bool(result.get("cached", False)),
        source=str(result.get("source") or "gemini-1.5-flash"),
        image_url=image_url,
    )
