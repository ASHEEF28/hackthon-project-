import re
from difflib import SequenceMatcher
from typing import Any, Dict, List

from app.config import settings
from app.services.gemini_service import GeminiService


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()


class OwnershipGuardianAgent:
    """Generates hidden-detail quiz questions and enforces 2/3 ownership verification."""

    REQUIRED_CORRECT = 2

    def __init__(self, gemini_service: GeminiService | None = None) -> None:
        self.gemini_service = gemini_service or GeminiService()

    def generate_questions(
        self,
        found_report: Dict[str, Any],
        lost_report: Dict[str, Any] | None = None,
    ) -> List[Dict[str, str]]:
        hidden_details = dict(found_report.get("private_details") or {})
        if not hidden_details and lost_report:
            hidden_details = dict(lost_report.get("private_details") or {})
        return self.gemini_service.generate_verification_questions(
            hidden_details=hidden_details,
            item_context=found_report,
        )

    def _is_answer_correct(self, question: str, expected: str, actual: str) -> bool:
        exp_norm = _normalize(expected)
        act_norm = _normalize(actual)
        if not exp_norm or not act_norm:
            return False
        if exp_norm == act_norm:
            return True
        exp_tokens = {t for t in exp_norm.split() if len(t) > 1}
        act_tokens = {t for t in act_norm.split() if len(t) > 1}
        if exp_norm in act_norm or (len(act_norm) >= 3 and act_norm in exp_norm):
            return True
        if exp_tokens and act_tokens:
            overlap = len(exp_tokens.intersection(act_tokens)) / len(exp_tokens)
            if overlap >= 0.5:
                return True
        if SequenceMatcher(None, exp_norm, act_norm).ratio() >= 0.78:
            return True

        # Ask live Gemini to evaluate legitimate real-world synonyms (e.g. "pendrive" vs "USB drive")
        if settings.is_gemini_configured:
            verdict = self.gemini_service.evaluate_semantic_answer(question, expected, actual)
            if verdict is True:
                return True

        return False

    def evaluate_answers(
        self,
        questions: List[Dict[str, str]],
        answers: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        answer_map = {int(a["index"]): str(a["answer"]) for a in answers}
        correct_count = 0
        feedback: List[str] = []

        for idx, q in enumerate(questions):
            question_text = str(q.get("question", ""))
            expected = str(q.get("expected_answer", ""))
            user_answer = answer_map.get(idx, "")
            if self._is_answer_correct(question_text, expected, user_answer):
                correct_count += 1
                feedback.append(f"Q{idx + 1}: Verified")
            else:
                feedback.append(f"Q{idx + 1}: Did not match hidden record")

        passed = correct_count >= min(self.REQUIRED_CORRECT, len(questions))
        return {
            "score": correct_count,
            "total": len(questions),
            "passed": passed,
            "feedback": feedback,
        }
