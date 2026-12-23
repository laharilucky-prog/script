"""AI Contradiction Detection Engine powered by Google Gemini 2.5 Flash + Pydantic validation.

Enforces strict grounding:
- Never invents facts or assumes missing explanations are confirmed contradictions.
- Distinguishes Confirmed Contradiction, Possible Inconsistency, and Insufficient Evidence.
- Computes confidence only when backed by actual retrieval coverage scores; otherwise leaves it null.
- When GEMINI_API_KEY is absent, clearly runs labelled Demo Mode without pretending live AI ran.
"""

from __future__ import annotations

import json
import re
import uuid
from typing import List, Optional, Tuple

from backend.config import AppConfig
from backend.models import (
    AnalysisCategory,
    ContradictionItem,
    FindingStatus,
    LLMAnalysisPayload,
    RAGCitation,
    ReviewStatus,
    Scene,
    SceneReference,
    Severity,
    utc_now_iso,
)

_SYSTEM_INSTRUCTION = """You are SceneWise, a senior television script supervisor and narrative continuity analyst.

Analyze ONLY the provided screenplay scene excerpts. Do NOT invent plot details, dates, timestamps, or character motives that are not explicitly present in the excerpts.

Critical classification rules:
1. "Confirmed Contradiction": Two or more explicit statements/actions in the provided scenes directly conflict with each other and cannot both be true without an explanation (e.g., Episode 2 says John sells/gives his blue car to David, and Episode 3 shows John still driving that same blue car with no transfer back; or a character explicitly asserts they have never met someone they spoke to in an earlier episode).
2. "Possible Inconsistency": The scenes appear tensioned or unusual (e.g., an object appears elsewhere, a character seems out of character, or time feels compressed), but an off-screen explanation could plausibly reconcile it. Do NOT label missing off-screen explanations as confirmed contradictions.
3. "Insufficient Evidence": The query asks about something the retrieved scenes do not fully establish. State clearly what evidence is missing.

Rules for citations & honesty:
- Every finding MUST cite exact `episode_number` and `scene_id` values present in the input.
- Quote or closely paraphrase actual lines from the input inside `evidence`.
- Provide practical, writer-friendly `suggested_correction` advice.
- Never fabricate exact dates/times unless written in the script.
- Return valid JSON matching the exact schema requested.
"""


class ContradictionDetector:
    """Runs Gemini 2.5 Flash analysis over retrieved multi-episode script scenes."""

    def __init__(self, config: AppConfig):
        self.config = config

    def analyze(
        self,
        project_id: str,
        report_id: str,
        category: str,
        scenes: List[Scene],
        citations: List[RAGCitation],
        user_query: str = "",
        is_demo_project: bool = False,
    ) -> Tuple[str, List[ContradictionItem], List[str], str, str]:
        """Execute continuity analysis.

        Returns:
            (summary, contradictions, notes, analysis_mode, model_used)
        """
        if not scenes:
            return (
                "No scenes were available for analysis. Upload and process at least one script first.",
                [],
                ["No script context retrieved."],
                "live" if self.config.has_gemini_key else "demo",
                self.config.gemini_model if self.config.has_gemini_key else "demo-no-api-key",
            )

        if self.config.has_gemini_key:
            return self._analyze_with_gemini(
                project_id=project_id,
                report_id=report_id,
                category=category,
                scenes=scenes,
                citations=citations,
                user_query=user_query,
            )

        # Clearly labelled Demo Mode when API key is missing
        return self._analyze_demo_mode(
            project_id=project_id,
            report_id=report_id,
            category=category,
            scenes=scenes,
            citations=citations,
            user_query=user_query,
            is_demo_project=is_demo_project,
        )

    def _analyze_with_gemini(
        self,
        project_id: str,
        report_id: str,
        category: str,
        scenes: List[Scene],
        citations: List[RAGCitation],
        user_query: str,
    ) -> Tuple[str, List[ContradictionItem], List[str], str, str]:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise RuntimeError("google-genai package is not installed. Run pip install -r requirements.txt.") from exc

        citation_scores = {c.scene_id: c.score for c in citations if c.score is not None}
        context_block = _format_scenes_for_prompt(scenes)

        focus_instruction = (
            f"Specific continuity question from editor: {user_query.strip()}\n"
            if user_query.strip()
            else "Conduct a thorough cross-episode continuity audit focused on the selected category.\n"
        )
        prompt = (
            f"Analysis Category: {category}\n"
            f"{focus_instruction}\n"
            f"Return JSON with this structure:\n"
            f'{{"summary": str, "analyzed_scope": str, "notes": [str], '
            f'"contradictions": [{{"category": str, "severity": "High"|"Medium"|"Low", '
            f'"finding_status": "Confirmed Contradiction"|"Possible Inconsistency"|"Insufficient Evidence", '
            f'"title": str, "episode_numbers": [int], '
            f'"scene_references": [{{"episode_number": int, "scene_id": str, "location": str, "excerpt": str}}], '
            f'"description": str, "explanation": str, "evidence": [str], '
            f'"suggested_correction": str, "entities_involved": [str]}}]}}\n\n'
            f"SCRIPT SCENES ({len(scenes)} retrieved):\n{context_block}"
        )

        client = genai.Client(api_key=self.config.gemini_api_key)
        response = client.models.generate_content(
            model=self.config.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=_SYSTEM_INSTRUCTION,
                temperature=0.15,
                response_mime_type="application/json",
                response_schema=LLMAnalysisPayload,
            ),
        )

        raw_text = (getattr(response, "text", None) or "").strip()
        payload = _parse_and_validate_payload(raw_text)

        valid_scene_ids = {s.scene_id for s in scenes}
        items: List[ContradictionItem] = []
        for idx, draft in enumerate(payload.contradictions, start=1):
            # Compute grounded confidence score only when all referenced scenes exist in retrieval hits
            ref_scores = [
                citation_scores[r.scene_id]
                for r in draft.scene_references
                if r.scene_id in citation_scores
            ]
            conf: Optional[float] = None
            basis: Optional[str] = None
            if ref_scores and all(r.scene_id in valid_scene_ids for r in draft.scene_references):
                conf = round(sum(ref_scores) / len(ref_scores), 3)
                basis = "Mean hybrid retrieval relevance across cited scenes (not a calibrated probability)."

            items.append(
                ContradictionItem(
                    id=f"CT-{report_id[-4:].upper()}-{idx:03d}",
                    report_id=report_id,
                    project_id=project_id,
                    category=draft.category or category,
                    severity=draft.severity,
                    finding_status=draft.finding_status,
                    title=draft.title or f"Finding #{idx}",
                    episode_numbers=sorted(set(draft.episode_numbers or [r.episode_number for r in draft.scene_references])),
                    scene_references=draft.scene_references,
                    description=draft.description,
                    explanation=draft.explanation,
                    evidence=draft.evidence,
                    suggested_correction=draft.suggested_correction,
                    entities_involved=draft.entities_involved,
                    confidence_score=conf,
                    confidence_basis=basis,
                    review_status=ReviewStatus.PENDING,
                    is_demo=False,
                    created_at=utc_now_iso(),
                )
            )

        notes = list(payload.notes or [])
        if payload.analyzed_scope:
            notes.insert(0, f"Scope: {payload.analyzed_scope}")
        return payload.summary, items, notes, "live", self.config.gemini_model

    def _analyze_demo_mode(
        self,
        project_id: str,
        report_id: str,
        category: str,
        scenes: List[Scene],
        citations: List[RAGCitation],
        user_query: str,
        is_demo_project: bool,
    ) -> Tuple[str, List[ContradictionItem], List[str], str, str]:
        """Transparent rule-based preview used ONLY when GEMINI_API_KEY is not configured.

        Clearly marks every result as Demo / Heuristic Preview so the user always knows
        live Gemini 2.5 Flash analysis has NOT executed.
        """
        notes = [
            "DEMO MODE: GEMINI_API_KEY is not configured. SceneWise ran a lightweight local rule check "
            "instead of Gemini 2.5 Flash. Add your GEMINI_API_KEY in Settings or .env for full AI analysis.",
        ]
        items: List[ContradictionItem] = []

        # Heuristic 1: Check explicit object transfer followed by earlier owner using object in a later episode
        transfer_re = re.compile(
            r"\b(?P<from>[A-Z][a-z]+)\s+(?:gives|gave|hands|handed|sells|sold)\s+(?:his|her|their|the|a|an)?\s*(?P<obj>[a-zA-Z\s]{2,24}?)\s+to\s+(?P<to>[A-Z][a-z]+)\b"
        )
        transfers = []
        for sc in scenes:
            for m in transfer_re.finditer(sc.raw_text):
                transfers.append((sc, m.group("from"), m.group("obj").strip().lower(), m.group("to"), m.group(0).strip()))

        for sc_t, from_p, obj_phrase, to_p, snippet in transfers:
            for sc_later in scenes:
                if (sc_later.episode_number, sc_later.scene_number) <= (sc_t.episode_number, sc_t.scene_number):
                    continue
                low_later = sc_later.raw_text.lower()
                if from_p.lower() in low_later and obj_phrase in low_later:
                    # Only flag if the transfer recipient isn't explicitly giving it back
                    if f"{to_p.lower()} gives" in low_later or f"{to_p.lower()} returns" in low_later:
                        continue
                    items.append(
                        ContradictionItem(
                            id=f"DEMO-{report_id[-4:].upper()}-{len(items)+1:03d}",
                            report_id=report_id,
                            project_id=project_id,
                            category=AnalysisCategory.OBJECT.value,
                            severity=Severity.HIGH,
                            finding_status=FindingStatus.POSSIBLE,
                            title=f"[Demo Rule Check] '{obj_phrase.title()}' ownership check ({from_p} → {to_p})",
                            episode_numbers=sorted({sc_t.episode_number, sc_later.episode_number}),
                            scene_references=[
                                SceneReference(
                                    episode_number=sc_t.episode_number,
                                    scene_id=sc_t.scene_id,
                                    location=sc_t.location,
                                    excerpt=snippet,
                                ),
                                SceneReference(
                                    episode_number=sc_later.episode_number,
                                    scene_id=sc_later.scene_id,
                                    location=sc_later.location,
                                    excerpt=sc_later.raw_text.replace("\n", " ")[:180],
                                ),
                            ],
                            description=(
                                f"In {sc_t.scene_id}, {from_p} transfers '{obj_phrase}' to {to_p}. "
                                f"Later in {sc_later.scene_id}, both '{from_p}' and '{obj_phrase}' appear again."
                            ),
                            explanation=(
                                "Rule-based preview detected a potential post-transfer reappearance without an obvious "
                                "return statement in the excerpt. Configure GEMINI_API_KEY to verify whether this is "
                                "a confirmed contradiction or has an off-screen/contextual explanation."
                            ),
                            evidence=[
                                f"{sc_t.scene_id}: \"{snippet}\"",
                                f"{sc_later.scene_id}: \"{sc_later.raw_text.replace(chr(10), ' ')[:160]}\"",
                            ],
                            suggested_correction=(
                                f"Either add a brief line explaining how {from_p} regained the {obj_phrase}, "
                                f"or clarify whether it is a different item."
                            ),
                            entities_involved=[from_p, to_p, obj_phrase.title()],
                            confidence_score=None,
                            confidence_basis=None,
                            review_status=ReviewStatus.PENDING,
                            is_demo=True,
                            created_at=utc_now_iso(),
                        )
                    )
                    if len(items) >= 3:
                        break

        # Filter by category if a specific one was chosen
        if category != AnalysisCategory.COMPLETE.value:
            items = [it for it in items if category.split()[0].lower() in it.category.lower()]

        eps = sorted({sc.episode_number for sc in scenes})
        if items:
            summary = (
                f"[DEMO MODE – Local Rule Preview] Scanned {len(scenes)} retrieved scene(s) across "
                f"Episode(s) {', '.join(map(str, eps))} and surfaced {len(items)} potential cue(s) requiring review. "
                f"Live Gemini 2.5 Flash analysis was NOT run because no API key is configured."
            )
        else:
            summary = (
                f"[DEMO MODE – Local Rule Preview] Retrieved {len(scenes)} scene(s) across "
                f"Episode(s) {', '.join(map(str, eps))}. No simple transfer-rule alerts matched the current filter "
                f"('{category}'). Connect a GEMINI_API_KEY in Settings for deep semantic continuity analysis."
            )
        if user_query.strip():
            notes.append(f"Received query (used for hybrid retrieval): \"{user_query.strip()}\"")

        return summary, items, notes, "demo", "demo-rule-preview"


def _format_scenes_for_prompt(scenes: List[Scene]) -> str:
    blocks = []
    for sc in scenes:
        meta = [
            f"Episode: {sc.episode_number}",
            f"Scene ID: {sc.scene_id}",
            f"Location: {sc.location}",
            f"Time of Day: {sc.time_of_day}",
        ]
        if sc.timeline_marker:
            meta.append(f"Explicit Timeline Marker: {sc.timeline_marker}")
        if sc.characters:
            meta.append(f"Characters: {', '.join(sc.characters)}")
        if sc.objects:
            meta.append(f"Objects: {', '.join(sc.objects)}")
        blocks.append(f"--- [{ ' | '.join(meta) }] ---\n{sc.raw_text}")
    return "\n\n".join(blocks)


def _parse_and_validate_payload(raw_text: str) -> LLMAnalysisPayload:
    if not raw_text:
        raise ValueError("Gemini returned an empty response.")
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Gemini response was not valid JSON: {exc}") from exc
    return LLMAnalysisPayload.model_validate(data)
