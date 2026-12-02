from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["likely_safe", "suspicious", "likely_scam"]


class CheckRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class RedFlag(BaseModel):
    code: str
    label: str
    evidence: str


class CheckResponse(BaseModel):
    id: int
    probability: float
    verdict: Verdict
    suspicious_terms: list[str]
    red_flags: list[RedFlag]
    model_version: str


class FeedbackRequest(BaseModel):
    is_scam: bool


class CheckSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    probability: float
    verdict: Verdict
    user_label: int | None
    created_at: datetime


class Stats(BaseModel):
    total_checks: int
    flagged_as_scam: int
    feedback_count: int
    feedback_agreement: float | None
    model_metrics: dict | None
