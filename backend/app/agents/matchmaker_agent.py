from typing import Any, Dict, List

from app.config import settings
from app.database import db
from app.services.gemini_fallbacks import cosine_similarity
from app.services.gemini_service import GeminiService
from app.services.matching_service import (
    build_text,
    filter_candidate_reports,
    label_for_score,
    score_match,
)


class MatchmakerAgent:
    """Pre-filters candidate reports, computes weighted + batched semantic scores, and explains matches."""

    def __init__(self, gemini_service: GeminiService | None = None) -> None:
        self.gemini_service = gemini_service or GeminiService()

    def find_and_record_matches(
        self, report: Dict[str, Any], min_score: float = 55.0
    ) -> List[Dict[str, Any]]:
        opposite_type = "found" if report["type"] == "lost" else "lost"
        pool = db.list_reports(report_type=opposite_type)
        candidates = filter_candidate_reports(report, pool)
        if not candidates:
            return []

        # Batch-embed the report and all candidates in a single Gemini API call when live
        embed_vectors: List[List[float] | None] = []
        if settings.is_gemini_configured:
            texts = [build_text(report)] + [build_text(c) for c in candidates]
            embed_vectors = self.gemini_service.embed_texts_batch(texts)

        report_vec = embed_vectors[0] if embed_vectors else None
        created_matches: List[Dict[str, Any]] = []

        for idx, candidate in enumerate(candidates):
            lost = report if report["type"] == "lost" else candidate
            found = candidate if report["type"] == "lost" else report

            existing = db.find_match_pair(lost["id"], found["id"])
            if existing:
                created_matches.append(existing)
                continue

            visual_cmp = self.gemini_service.compare_item_images(lost, found)
            visual_override = visual_cmp["visual_similarity"] if visual_cmp else None
            scored = score_match(lost, found, visual_override=visual_override)

            cand_vec = embed_vectors[idx + 1] if len(embed_vectors) > idx + 1 else None
            if report_vec is not None and cand_vec is not None:
                embed_sim = cosine_similarity(report_vec, cand_vec)
                blended_text = round(0.5 * (scored["breakdown"]["text"] / 100.0) + 0.5 * embed_sim, 4)
                delta = (blended_text - (scored["breakdown"]["text"] / 100.0)) * 25.0
                scored["breakdown"]["text"] = round(blended_text * 100, 2)
                scored["score"] = round(max(0.0, min(100.0, scored["score"] + delta)), 2)
                scored["label"] = label_for_score(scored["score"])

            if scored["score"] < min_score:
                continue

            explanation = self.gemini_service.explain_match(lost, found, scored["breakdown"])
            if visual_cmp and visual_cmp.get("visual_notes"):
                explanation = f"{explanation} Visual check: {visual_cmp['visual_notes']}"

            match_record = db.create_match(
                {
                    "lost_report_id": lost["id"],
                    "found_report_id": found["id"],
                    "score": scored["score"],
                    "breakdown": scored["breakdown"],
                    "explanation": explanation,
                    "status": "pending",
                }
            )
            db.update_report_status(lost["id"], "matched")
            db.update_report_status(found["id"], "matched")
            created_matches.append(match_record)

        created_matches.sort(key=lambda m: float(m.get("score", 0)), reverse=True)
        return created_matches
