"""Contracts passed between pipeline stages. The extension mirrors these in src/shared/types.ts."""
from typing import Literal
from pydantic import BaseModel, Field

ValidationStatus = Literal["unvalidated-demo", "expert-reviewed", "validated"]
Intent = Literal["statement", "question-yesno", "question-wh", "instruction", "warning", "emergency", "greeting"]


class Transcript(BaseModel):
    text: str
    language: str
    language_probability: float | None = None
    english: str | None = None  # English pivot used by the understanding stage
    final: bool = True


class Caption(BaseModel):
    language: str
    text: str
    available: bool = True
    note: str | None = None


class Understanding(BaseModel):
    intent: Intent
    negated: bool = False
    keywords: list[str] = Field(default_factory=list)
    entities: list[str] = Field(default_factory=list)
    urgent: bool = False


class NonManual(BaseModel):
    """ISL grammatical markers only. This is NOT emotion classification."""
    brows: Literal["neutral", "raised", "furrowed"] = "neutral"
    headshake: bool = False


class GlossPlan(BaseModel):
    glosses: list[str]
    unsupported: list[str] = Field(default_factory=list)
    non_manual: NonManual = Field(default_factory=NonManual)


class PlannedSign(BaseModel):
    sign_id: str
    gloss: str
    validation_status: ValidationStatus
    animation: str


class GesturePlan(BaseModel):
    playable: bool
    signs: list[PlannedSign] = Field(default_factory=list)
    non_manual: NonManual = Field(default_factory=NonManual)
    fallback_reason: str | None = None
    unsupported: list[str] = Field(default_factory=list)
    all_validated: bool = False
    partial: bool = False  # demo mode: unknown words were skipped


class PipelineResult(BaseModel):
    type: Literal["result"] = "result"
    utterance_id: int
    transcript: Transcript
    caption: Caption
    understanding: Understanding
    plan: GesturePlan
    latency_ms: dict[str, float] = Field(default_factory=dict)


class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    caption_language: str = "en"
    validated_only: bool = False
    demo_mode: bool = False
