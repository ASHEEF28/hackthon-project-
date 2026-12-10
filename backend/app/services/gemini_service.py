import hashlib
import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.config import settings
from app.database import db
from app.services.gemini_fallbacks import (
    cosine_similarity,
    fallback_chat,
    fallback_clues,
    fallback_extract,
    fallback_questions,
    report_to_search_doc,
)

logger = logging.getLogger(__name__)


class GeminiService:
    """Google Gemini API service (google-genai SDK) with SHA-256 caching, batched embeddings, and fallbacks."""

    MODEL_CANDIDATES = (
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.5-flash",
        "gemini-flash-latest",
        "gemini-2.5-flash",
    )
    EMBED_CANDIDATES = ("gemini-embedding-001", "gemini-embedding-2", "text-embedding-004")

    def _get_client(self, api_key_override: Optional[str] = None):
        api_key = (api_key_override if api_key_override is not None else settings.GEMINI_API_KEY).strip()
        if not api_key:
            return None
        try:
            from google import genai

            return genai.Client(api_key=api_key)
        except Exception as exc:
            logger.warning("Failed to initialize Gemini client: %s", exc)
            return None

    def _candidate_models(self) -> List[str]:
        preferred = settings._active_gemini_model or settings.GEMINI_MODEL
        ordered = [preferred] + [m for m in self.MODEL_CANDIDATES if m != preferred]
        return [m for m in ordered if m]

    def _generate(
        self,
        contents: Any,
        expect_json: bool = False,
        api_key_override: Optional[str] = None,
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Invoke Gemini API with model fallback cascade. Returns (text, model_used, error)."""
        client = self._get_client(api_key_override)
        if client is None:
            return None, None, "GEMINI_API_KEY is not configured"

        from google.genai import types

        config = types.GenerateContentConfig(response_mime_type="application/json") if expect_json else None
        last_error: Optional[str] = None
        for model_name in self._candidate_models():
            try:
                kwargs: Dict[str, Any] = {"model": model_name, "contents": contents}
                if config is not None:
                    kwargs["config"] = config
                response = client.models.generate_content(**kwargs)
                text = (response.text or "").strip()
                if text:
                    object.__setattr__(settings, "_active_gemini_model", model_name)
                    return text, model_name, None
            except Exception as exc:
                last_error = str(exc)
                logger.warning("Gemini model %s call failed: %s", model_name, last_error[:180])
                lower_err = last_error.lower()
                if any(tok in lower_err for tok in ("api_key", "api key", "401", "403", "permission")):
                    break
        return None, None, last_error or "Gemini generation failed"

    def verify_connection(self, api_key_override: Optional[str] = None) -> Dict[str, Any]:
        """Test live connectivity against the Google Gemini API."""
        start = time.perf_counter()
        text, model_used, err = self._generate(
            'Return ONLY valid JSON: {"ok": true, "agent": "KhojAI Gemini Detective"}',
            expect_json=True,
            api_key_override=api_key_override,
        )
        latency_ms = int(round((time.perf_counter() - start) * 1000))
        if text and model_used:
            return {"connected": True, "model": model_used, "latency_ms": latency_ms, "error": None}
        return {
            "connected": False,
            "model": None,
            "latency_ms": latency_ms,
            "error": err or "Could not reach Gemini",
        }

    def _compute_cache_key(self, prefix: str, payload: bytes) -> str:
        return f"{prefix}:{hashlib.sha256(payload).hexdigest()}"

    def analyse_item_text(self, description: str) -> Dict[str, Any]:
        return self.analyse_item(description=description, image_bytes=None)

    def analyse_item(
        self,
        description: str = "",
        image_bytes: Optional[bytes] = None,
        mime_type: str = "image/jpeg",
    ) -> Dict[str, Any]:
        raw_key_material = (description or "").encode("utf-8") + (image_bytes or b"")
        mode_tag = "live" if settings.is_gemini_configured else "demo"
        cache_key = self._compute_cache_key(f"vision:{mode_tag}", raw_key_material)
        cached = db.get_cached_analysis(cache_key)
        if cached:
            return {**cached, "cached": True}

        result: Optional[Dict[str, Any]] = None
        if settings.is_gemini_configured:
            try:
                from google.genai import types

                prompt = (
                    "You are the Gemini Vision Detective Agent for KhojAI, an AI-powered lost and found platform.\n"
                    "Extract structured item attributes from the provided image and/or report description.\n"
                    "Return ONLY valid JSON with keys:\n"
                    "category (lowercase string), colour (lowercase string or null), brand (string or null), "
                    "ocr_text (string or null), distinctive_features (array of short strings), confidence (0..1).\n\n"
                    f"Report description:\n{description or 'No additional description provided.'}"
                )
                contents: List[Any] = [prompt]
                if image_bytes:
                    contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
                raw_text, model_used, _ = self._generate(contents, expect_json=True)
                if raw_text:
                    parsed = self._safe_json(raw_text)
                    if isinstance(parsed, dict) and parsed.get("category"):
                        parsed["category"] = str(parsed["category"]).strip().lower()
                        parsed["source"] = model_used or settings.GEMINI_MODEL
                        parsed["cached"] = False
                        result = parsed
            except Exception as exc:
                logger.warning("Gemini analyse_item failed, falling back: %s", exc)

        if result is None:
            result = fallback_extract(description, has_image=bool(image_bytes))

        db.save_cached_analysis(cache_key, result)
        return result

    def _load_local_raster_image(self, image_url: Optional[str]) -> Optional[Tuple[bytes, str]]:
        if not image_url or not image_url.startswith("/uploads/"):
            return None
        file_path = Path(settings.STORAGE_DIR) / Path(image_url).name
        if not file_path.exists():
            return None
        mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
        mime = mime_map.get(file_path.suffix.lower())
        return (file_path.read_bytes(), mime) if mime else None

    def compare_item_images(self, lost: Dict[str, Any], found: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Compare two uploaded item photos side-by-side via Gemini Multimodal Vision."""
        if not settings.is_gemini_configured:
            return None
        lost_img = self._load_local_raster_image(lost.get("image_url"))
        found_img = self._load_local_raster_image(found.get("image_url"))
        if not lost_img or not found_img:
            return None

        cache_key = self._compute_cache_key("img_cmp", lost_img[0][:2048] + found_img[0][:2048])
        cached = db.get_cached_analysis(cache_key)
        if cached:
            return cached

        try:
            from google.genai import types

            prompt = (
                "Compare these two lost-and-found photos (first is LOST item, second is FOUND item).\n"
                "Evaluate whether they depict the same physical item based on shape, colour, brand, wear, and accessories.\n"
                'Return ONLY JSON: {"visual_similarity": <float 0..1>, "visual_notes": "<one concise sentence>"}'
            )
            contents = [
                prompt,
                types.Part.from_bytes(data=lost_img[0], mime_type=lost_img[1]),
                types.Part.from_bytes(data=found_img[0], mime_type=found_img[1]),
            ]
            raw_text, model_used, _ = self._generate(contents, expect_json=True)
            if raw_text:
                parsed = self._safe_json(raw_text)
                if isinstance(parsed, dict) and "visual_similarity" in parsed:
                    out = {
                        "visual_similarity": max(0.0, min(1.0, float(parsed["visual_similarity"]))),
                        "visual_notes": str(parsed.get("visual_notes") or ""),
                        "source": model_used or settings.GEMINI_MODEL,
                    }
                    db.save_cached_analysis(cache_key, out)
                    return out
        except Exception as exc:
            logger.warning("Gemini compare_item_images failed: %s", exc)
        return None

    def embed_texts_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Batch-embed uncached texts in a single Gemini API request to minimize latency."""
        if not texts or not settings.is_gemini_configured:
            return [None] * len(texts)

        results: List[Optional[List[float]]] = [None] * len(texts)
        missing_indices: List[int] = []
        missing_texts: List[str] = []

        for idx, raw in enumerate(texts):
            cleaned = (raw or "").strip()
            if not cleaned:
                continue
            cache_key = self._compute_cache_key("embed", cleaned.encode("utf-8"))
            cached = db.get_cached_analysis(cache_key)
            if cached and isinstance(cached.get("values"), list):
                results[idx] = cached["values"]
            else:
                missing_indices.append(idx)
                missing_texts.append(cleaned)

        if not missing_texts:
            return results

        client = self._get_client()
        if client is None:
            return results

        ordered = [settings.GEMINI_EMBEDDING_MODEL] + [
            m for m in self.EMBED_CANDIDATES if m != settings.GEMINI_EMBEDDING_MODEL
        ]
        for model_name in ordered:
            try:
                resp = client.models.embed_content(model=model_name, contents=missing_texts)
                embeddings = getattr(resp, "embeddings", None)
                if embeddings and len(embeddings) == len(missing_texts):
                    for pos, emb in enumerate(embeddings):
                        values = list(emb.values)
                        orig_idx = missing_indices[pos]
                        results[orig_idx] = values
                        c_key = self._compute_cache_key("embed", missing_texts[pos].encode("utf-8"))
                        db.save_cached_analysis(c_key, {"values": values})
                    return results
            except Exception as exc:
                logger.warning("Batch embedding with %s failed: %s", model_name, exc)
        return results

    def embed_text(self, text: str) -> Optional[List[float]]:
        return self.embed_texts_batch([text])[0]

    def semantic_similarity(self, text_a: str, text_b: str) -> Optional[float]:
        vec_a, vec_b = self.embed_texts_batch([text_a, text_b])
        if vec_a and vec_b:
            return cosine_similarity(vec_a, vec_b)
        return None

    def semantic_search_reports(
        self,
        query: str,
        public_reports: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        q_clean = (query or "").strip()
        if not q_clean:
            return [{"report": r, "relevance": 1.0, "method": "default"} for r in public_reports]

        docs = [report_to_search_doc(r) for r in public_reports]
        all_vecs = self.embed_texts_batch([q_clean] + docs) if settings.is_gemini_configured else []
        query_vec = all_vecs[0] if all_vecs else None
        doc_vecs = all_vecs[1:] if all_vecs else [None] * len(public_reports)

        q_tokens = {t for t in re.findall(r"[a-z0-9]+", q_clean.lower()) if len(t) > 1}
        scored: List[Dict[str, Any]] = []

        for idx, r in enumerate(public_reports):
            d_vec = doc_vecs[idx] if idx < len(doc_vecs) else None
            if query_vec is not None and d_vec is not None:
                sim = cosine_similarity(query_vec, d_vec)
                scored.append({"report": r, "relevance": round(sim, 3), "method": "gemini-embeddings"})
                continue

            doc_text = docs[idx].lower()
            doc_tokens = set(re.findall(r"[a-z0-9]+", doc_text))
            overlap = len(q_tokens.intersection(doc_tokens)) / max(1, len(q_tokens))
            substr_bonus = 0.35 if q_clean.lower() in doc_text else 0.0
            scored.append(
                {
                    "report": r,
                    "relevance": round(min(1.0, overlap + substr_bonus), 3),
                    "method": "keyword-fallback",
                }
            )

        scored.sort(key=lambda x: x["relevance"], reverse=True)
        return scored

    def explain_match(self, lost: Dict[str, Any], found: Dict[str, Any], breakdown: Dict[str, Any]) -> str:
        mode_tag = "live" if settings.is_gemini_configured else "demo"
        cache_key = self._compute_cache_key(
            f"explain:{mode_tag}",
            json.dumps(
                {"lost": lost.get("id"), "found": found.get("id"), "breakdown": breakdown},
                sort_keys=True,
                default=str,
            ).encode("utf-8"),
        )
        cached = db.get_cached_analysis(cache_key)
        if cached and isinstance(cached.get("explanation"), str):
            return cached["explanation"]

        explanation: Optional[str] = None
        if settings.is_gemini_configured:
            safe_lost = {k: v for k, v in lost.items() if k != "private_details"}
            safe_found = {k: v for k, v in found.items() if k != "private_details"}
            prompt = (
                "Explain in exactly 2 short sentences why these two lost-and-found reports may match. "
                "Mention strongest visual, text, location, and time clues. Do not reveal private details.\n\n"
                f"Lost report:\n{json.dumps(safe_lost, default=str)}\n\n"
                f"Found report:\n{json.dumps(safe_found, default=str)}\n\n"
                f"Score breakdown:\n{json.dumps(breakdown, default=str)}"
            )
            raw_text, _, _ = self._generate(prompt, expect_json=False)
            if raw_text:
                explanation = raw_text.strip()

        if not explanation:
            colour = found.get("colour") or lost.get("colour") or ""
            brand = found.get("brand") or lost.get("brand") or ""
            category = found.get("category") or lost.get("category") or "item"
            features = ", ".join((lost.get("distinctive_features") or [])[:2]) or "matching physical traits"
            explanation = (
                f"Both reports describe a {colour} {brand} {category} featuring {features}. "
                f"The item moved plausibly from {lost.get('zone', 'reported area')} to "
                f"{found.get('zone', 'pickup area')} with strong visual and metadata alignment."
            ).replace("  ", " ")

        db.save_cached_analysis(cache_key, {"explanation": explanation})
        return explanation

    def generate_verification_questions(
        self,
        hidden_details: Dict[str, Any],
        item_context: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, str]]:
        if not hidden_details:
            return fallback_questions({}, item_context or {})

        if settings.is_gemini_configured:
            try:
                prompt = (
                    "Generate 3 ownership verification questions for a lost-and-found item.\n"
                    "Use only hidden/private details. Questions must be answerable by the real owner "
                    "but not visible on the public board.\n"
                    'Return ONLY valid JSON array: [{"question": "...", "expected_answer": "..."}, ...]\n\n'
                    f"Hidden details:\n{json.dumps(hidden_details, default=str)}"
                )
                raw_text, _, _ = self._generate(prompt, expect_json=True)
                if raw_text:
                    parsed = self._safe_json(raw_text)
                    if isinstance(parsed, list) and len(parsed) >= 3:
                        return [
                            {
                                "question": str(item["question"]),
                                "expected_answer": str(item["expected_answer"]),
                            }
                            for item in parsed[:3]
                        ]
            except Exception as exc:
                logger.warning("Gemini question generation failed, falling back: %s", exc)

        return fallback_questions(hidden_details, item_context or {})

    def evaluate_semantic_answer(self, question: str, expected: str, actual: str) -> Optional[bool]:
        if not settings.is_gemini_configured:
            return None
        try:
            prompt = (
                "You are the strict KhojAI Ownership Guardian verifier.\n"
                "Decide whether the claimant's answer refers to the same real-world detail as the expected answer.\n"
                "Accept genuine synonyms/abbreviations, but reject guesses or unrelated items.\n"
                'Return ONLY JSON: {"match": true} or {"match": false}.\n\n'
                f"Question: {question}\nExpected hidden detail: {expected}\nClaimant answer: {actual}"
            )
            raw_text, _, _ = self._generate(prompt, expect_json=True)
            if raw_text:
                parsed = self._safe_json(raw_text)
                if isinstance(parsed, dict) and isinstance(parsed.get("match"), bool):
                    return parsed["match"]
        except Exception as exc:
            logger.warning("Gemini semantic verification failed: %s", exc)
        return None

    def suggest_private_clues(self, category: str, description: str = "") -> Dict[str, Any]:
        if settings.is_gemini_configured:
            try:
                prompt = (
                    "Suggest 3 specific, non-public ownership verification clues for this lost-and-found item.\n"
                    'Return ONLY JSON: {"inner_zip_item": "...", "sticker": "...", "keychain": "...", "tips": ["...", "..."]}\n\n'
                    f"Category: {category}\nDescription: {description}"
                )
                raw_text, model_used, _ = self._generate(prompt, expect_json=True)
                if raw_text:
                    parsed = self._safe_json(raw_text)
                    if isinstance(parsed, dict):
                        return {**parsed, "source": model_used or settings.GEMINI_MODEL}
            except Exception as exc:
                logger.warning("Gemini clue suggestion failed, falling back: %s", exc)
        return fallback_clues(category)

    def detective_chat(
        self,
        message: str,
        public_reports: List[Dict[str, Any]],
        matches: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        safe_reports = [
            {
                k: r.get(k)
                for k in (
                    "id",
                    "type",
                    "category",
                    "colour",
                    "brand",
                    "ocr_text",
                    "distinctive_features",
                    "description",
                    "zone",
                    "status",
                )
            }
            for r in public_reports
        ]
        safe_matches = [{k: m.get(k) for k in ("id", "score", "status", "explanation")} for m in matches]

        if settings.is_gemini_configured:
            prompt = (
                "You are KhojAI Detective, an intelligent lost-and-found AI assistant.\n"
                "Answer concisely using ONLY the sanitized public reports and matches below. "
                "NEVER fabricate private details.\n\n"
                f"Public Reports:\n{json.dumps(safe_reports, default=str)}\n\n"
                f"Active Matches:\n{json.dumps(safe_matches, default=str)}\n\n"
                f"User Question: {message}"
            )
            raw_text, model_used, _ = self._generate(prompt, expect_json=False)
            if raw_text:
                return {
                    "reply": raw_text.strip(),
                    "source": model_used or settings.GEMINI_MODEL,
                    "live": True,
                }

        return fallback_chat(message, safe_reports, safe_matches)

    def _safe_json(self, text: str) -> Any:
        cleaned = text.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)
