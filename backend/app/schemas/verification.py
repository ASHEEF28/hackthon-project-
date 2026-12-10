from typing import List, Optional

from pydantic import BaseModel, Field


class VerificationQuestionPublic(BaseModel):
    index: int
    question: str
    hint: Optional[str] = None


class VerificationStartResponse(BaseModel):
    match_id: str
    questions: List[VerificationQuestionPublic]
    attempts: int = 0
    passed: bool = False
    score: int = 0
    required_score: int = 2
    handover_token: Optional[str] = None


class VerificationAnswerItem(BaseModel):
    index: int = Field(..., ge=0, le=10)
    answer: str = Field(..., min_length=1, max_length=300)


class VerificationSubmitRequest(BaseModel):
    answers: List[VerificationAnswerItem] = Field(..., min_length=1, max_length=5)


class VerificationResultResponse(BaseModel):
    match_id: str
    score: int
    total: int
    passed: bool
    attempts: int
    feedback: List[str] = Field(default_factory=list)
    handover_token: Optional[str] = None
    pickup_desk: Optional[str] = None
