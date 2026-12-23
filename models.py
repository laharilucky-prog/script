"""Pydantic v2 data models for SceneWise."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AnalysisCategory(str, Enum):
    CHARACTER = "Character Contradictions"
    OBJECT = "Object Continuity Errors"
    TIMELINE = "Timeline Conflicts"
    DIALOGUE = "Dialogue Inconsistencies"
    STORYLINE = "Storyline Contradictions"
    COMPLETE = "Complete Narrative Analysis"


class Severity(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class FindingStatus(str, Enum):
    CONFIRMED = "Confirmed Contradiction"
    POSSIBLE = "Possible Inconsistency"
    INSUFFICIENT = "Insufficient Evidence"


class ReviewStatus(str, Enum):
    PENDING = "Pending"
    REVIEWED = "Reviewed"
    ACCEPTED = "Accepted Suggestion"
    DISMISSED = "Dismissed"


class SceneDialogueLine(BaseModel):
    character: str
    line: str


class Scene(BaseModel):
    id: str
    project_id: str
    episode_id: str
    episode_number: int
    scene_id: str  # e.g., "EP02-SC04"
    scene_number: int
    heading: str = ""
    location: str = "Unspecified Location"
    time_of_day: str = "Unspecified"
    timeline_marker: str = ""  # Only populated if explicitly stated in source script
    characters: List[str] = Field(default_factory=list)
    objects: List[str] = Field(default_factory=list)
    events: List[str] = Field(default_factory=list)
    dialogue: List[SceneDialogueLine] = Field(default_factory=list)
    raw_text: str = ""
    chunk_hash: str = ""


class Episode(BaseModel):
    id: str
    project_id: str
    episode_number: int
    title: str
    filename: str
    file_type: str
    file_size_bytes: int
    content_hash: str
    processing_status: str = "Processed"
    scene_count: int = 0
    character_count: int = 0
    object_count: int = 0
    uploaded_at: str = Field(default_factory=utc_now_iso)
    raw_excerpt: str = ""


class Project(BaseModel):
    id: str
    owner_id: str = "local-user"
    name: str
    series_title: str = ""
    description: str = ""
    genre: str = "Drama"
    status: str = "Active"
    is_demo: bool = False
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class SceneReference(BaseModel):
    episode_number: int
    scene_id: str
    location: str = ""
    excerpt: str = ""


class ContradictionItem(BaseModel):
    id: str = Field(default="")
    report_id: str = Field(default="")
    project_id: str = Field(default="")
    category: str = Field(description="Category such as Object Continuity Errors, Character Contradictions, Timeline Conflicts, Dialogue Inconsistencies, or Storyline Contradictions.")
    severity: Severity = Severity.MEDIUM
    finding_status: FindingStatus = FindingStatus.POSSIBLE
    title: str = ""
    episode_numbers: List[int] = Field(default_factory=list)
    scene_references: List[SceneReference] = Field(default_factory=list)
    description: str
    explanation: str
    evidence: List[str] = Field(default_factory=list)
    suggested_correction: str
    entities_involved: List[str] = Field(default_factory=list)
    confidence_score: Optional[float] = Field(
        default=None,
        description="Optional calibrated score 0.0-1.0 only when backed by an actual retrieval/verification scoring method; null otherwise.",
    )
    confidence_basis: Optional[str] = Field(
        default=None,
        description="Method explaining how confidence_score was computed.",
    )
    review_status: ReviewStatus = ReviewStatus.PENDING
    is_demo: bool = False
    created_at: str = Field(default_factory=utc_now_iso)

    @field_validator("confidence_score")
    @classmethod
    def clamp_score(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        return round(max(0.0, min(1.0, float(v))), 3)


class LLMContradictionDraft(BaseModel):
    """Schema passed to Gemini structured JSON output."""

    category: str
    severity: Severity
    finding_status: FindingStatus
    title: str
    episode_numbers: List[int] = Field(default_factory=list)
    scene_references: List[SceneReference] = Field(default_factory=list)
    description: str
    explanation: str
    evidence: List[str] = Field(default_factory=list)
    suggested_correction: str
    entities_involved: List[str] = Field(default_factory=list)


class LLMAnalysisPayload(BaseModel):
    """Top-level structured output validated from Gemini 2.5 Flash."""

    summary: str
    analyzed_scope: str = ""
    contradictions: List[LLMContradictionDraft] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)


class AnalysisReport(BaseModel):
    id: str
    project_id: str
    title: str
    category: str
    query: str = ""
    episode_numbers: List[int] = Field(default_factory=list)
    summary: str = ""
    analysis_mode: str = "live"  # "live" | "demo"
    model_used: str = ""
    embedding_model: str = ""
    scenes_retrieved: int = 0
    total_contradictions: int = 0
    high_severity_count: int = 0
    notes: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


class CharacterProfile(BaseModel):
    name: str
    description: str = ""
    first_appearance: str = ""
    total_appearances: int = 0
    episodes: List[int] = Field(default_factory=list)
    scene_ids: List[str] = Field(default_factory=list)
    relationships: Dict[str, int] = Field(default_factory=dict)
    known_facts: List[str] = Field(default_factory=list)
    important_events: List[str] = Field(default_factory=list)
    dialogue_samples: List[Dict[str, Any]] = Field(default_factory=list)


class OwnershipChange(BaseModel):
    episode_number: int
    scene_id: str
    from_owner: str = ""
    to_owner: str = ""
    action: str = ""
    excerpt: str = ""


class ObjectProfile(BaseModel):
    name: str
    first_appearance: str = ""
    last_appearance: str = ""
    current_owner: str = "Unspecified"
    previous_owner: str = "None recorded"
    episodes: List[int] = Field(default_factory=list)
    scene_ids: List[str] = Field(default_factory=list)
    ownership_changes: List[OwnershipChange] = Field(default_factory=list)
    has_potential_conflict: bool = False
    conflict_note: str = ""


class RAGCitation(BaseModel):
    episode_number: int
    scene_id: str
    location: str = ""
    score: Optional[float] = None
    match_type: str = "semantic"  # "semantic" | "entity" | "hybrid"
    excerpt: str = ""


class ChatMessage(BaseModel):
    id: str
    project_id: str
    role: str  # "user" | "assistant"
    content: str
    citations: List[RAGCitation] = Field(default_factory=list)
    mode: str = "live"  # "live" | "demo"
    created_at: str = Field(default_factory=utc_now_iso)


class ActivityEvent(BaseModel):
    id: str
    project_id: str
    event_type: str  # "upload" | "analysis" | "report" | "review" | "project"
    title: str
    detail: str = ""
    created_at: str = Field(default_factory=utc_now_iso)


class SystemHealth(BaseModel):
    gemini_configured: bool
    gemini_model: str
    qdrant_mode: str  # "local" | "remote" | "fallback"
    qdrant_ready: bool
    qdrant_detail: str
    embedding_model: str
    embedding_backend: str
    embedding_ready: bool
    embedding_detail: str
    sqlite_ready: bool
    demo_mode_active: bool
