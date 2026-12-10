from typing import Any, Dict, Optional

from app.services.gemini_service import GeminiService


class VisionDetectiveAgent:
    """Extracts structured item DNA (category, colour, brand, OCR, clues) via Gemini 1.5 Flash."""

    def __init__(self, gemini_service: GeminiService | None = None) -> None:
        self.gemini_service = gemini_service or GeminiService()

    def analyse(
        self,
        description: str = "",
        image_bytes: Optional[bytes] = None,
        mime_type: str = "image/jpeg",
    ) -> Dict[str, Any]:
        return self.gemini_service.analyse_item(
            description=description,
            image_bytes=image_bytes,
            mime_type=mime_type,
        )

    def enrich_report(self, report_data: Dict[str, Any]) -> Dict[str, Any]:
        existing = report_data.get("gemini_analysis") or {}
        if existing.get("category") and existing.get("confidence"):
            return report_data

        text_context = " ".join(
            part
            for part in [
                report_data.get("category") or "",
                report_data.get("colour") or "",
                report_data.get("brand") or "",
                report_data.get("ocr_text") or "",
                report_data.get("description") or "",
                ", ".join(report_data.get("distinctive_features") or []),
            ]
            if part
        )
        analysis = self.gemini_service.analyse_item_text(text_context)
        report_data["gemini_analysis"] = analysis
        if not report_data.get("colour") and analysis.get("colour"):
            report_data["colour"] = analysis["colour"]
        if not report_data.get("brand") and analysis.get("brand"):
            report_data["brand"] = analysis["brand"]
        if not report_data.get("ocr_text") and analysis.get("ocr_text"):
            report_data["ocr_text"] = analysis["ocr_text"]
        if not report_data.get("distinctive_features") and analysis.get("distinctive_features"):
            report_data["distinctive_features"] = analysis["distinctive_features"]
        return report_data
