"""Hybrid multi-episode RAG retriever combining semantic Qdrant search + exact entity matching.

Strictly scoped to a single `project_id` so scripts from one project can never
leak into another project's retrieval results.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

from backend.database import Database
from backend.models import RAGCitation, Scene
from backend.vector_store import VectorStoreManager

_WORD_RE = re.compile(r"[a-zA-Z0-9\-']{2,}")
_STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
    "have", "has", "had", "does", "did", "any", "all", "about", "what", "when",
    "where", "which", "who", "how", "why", "into", "after", "before", "between",
    "across", "there", "their", "them", "they", "her", "his", "she", "him",
    "episode", "episodes", "scene", "scenes", "script", "scripts", "story",
    "check", "find", "list", "show", "tell", "give", "using", "used", "same",
}


class HybridRetriever:
    """Retrieves relevant scenes across multiple episodes using LlamaIndex/Qdrant + exact entity matching."""

    def __init__(self, db: Database, vector_store: VectorStoreManager):
        self.db = db
        self.vector_store = vector_store

    def retrieve(
        self,
        project_id: str,
        query: str,
        top_k: int = 12,
        episode_numbers: Optional[List[int]] = None,
        cross_episode_expand: bool = True,
    ) -> Tuple[List[Scene], List[RAGCitation]]:
        """Retrieve ranked multi-episode scenes strictly within `project_id`."""
        all_scenes = self.db.list_scenes(project_id)
        if not all_scenes:
            return [], []

        scene_by_code: Dict[str, Scene] = {sc.scene_id: sc for sc in all_scenes}
        scores: Dict[str, float] = {}
        match_types: Dict[str, str] = {}

        # 1. Semantic retrieval via Qdrant (always search ALL episodes if cross_episode_expand=True)
        qdrant_filter_eps = None if cross_episode_expand else episode_numbers
        q_hits = self.vector_store.search(
            project_id=project_id,
            query=query,
            top_k=max(top_k, 12),
            episode_numbers=qdrant_filter_eps,
        )
        for hit in q_hits:
            sc_code = hit["payload"].get("scene_id", "")
            if sc_code in scene_by_code:
                scores[sc_code] = max(scores.get(sc_code, 0.0), float(hit["score"]))
                match_types[sc_code] = "semantic"

        # 2. Exact entity & keyword matching across ALL episodes
        entities = self._extract_query_entities(query, all_scenes)
        keywords = [w for w in _WORD_RE.findall(query.lower()) if w not in _STOPWORDS]

        for sc in all_scenes:
            if not cross_episode_expand and episode_numbers and sc.episode_number not in episode_numbers:
                continue
            blob = " ".join(
                [
                    sc.scene_id,
                    sc.location,
                    sc.time_of_day,
                    sc.timeline_marker,
                    " ".join(sc.characters),
                    " ".join(sc.objects),
                    " ".join(sc.events),
                    sc.raw_text,
                ]
            ).lower()

            entity_hits = sum(1 for ent in entities if ent in blob)
            kw_hits = sum(1 for kw in keywords if kw in blob)
            bonus = 0.0
            if entity_hits > 0:
                bonus += min(0.55, 0.22 * entity_hits)
            if kw_hits > 0:
                bonus += min(0.30, 0.06 * kw_hits)
            if bonus > 0:
                prev = scores.get(sc.scene_id, 0.0)
                scores[sc.scene_id] = prev + bonus
                match_types[sc.scene_id] = "hybrid" if prev > 0 else "entity"

        # 3. Also prefer selected episodes subtly so requested scope is represented
        if episode_numbers:
            ep_set = set(episode_numbers)
            for sc in all_scenes:
                if sc.episode_number in ep_set and sc.scene_id in scores:
                    scores[sc.scene_id] += 0.08

        # 4. If query is broad (e.g., Complete Narrative Analysis) and few matches, include representative scenes across episodes
        if len(scores) < min(top_k, len(all_scenes)):
            target_scenes = (
                [s for s in all_scenes if s.episode_number in set(episode_numbers)]
                if episode_numbers and not cross_episode_expand
                else all_scenes
            )
            for sc in target_scenes:
                if sc.scene_id not in scores:
                    scores[sc.scene_id] = 0.05
                    match_types[sc.scene_id] = "context"

        ranked_codes = sorted(scores.keys(), key=lambda c: (-scores[c], scene_by_code[c].episode_number, scene_by_code[c].scene_number))
        selected_codes = ranked_codes[:top_k]

        scenes_out: List[Scene] = []
        citations: List[RAGCitation] = []
        for code in selected_codes:
            sc = scene_by_code[code]
            scenes_out.append(sc)
            excerpt = sc.raw_text.replace("\n", " ").strip()[:220]
            citations.append(
                RAGCitation(
                    episode_number=sc.episode_number,
                    scene_id=sc.scene_id,
                    location=sc.location,
                    score=round(min(1.0, scores[code]), 3),
                    match_type=match_types.get(code, "context"),
                    excerpt=excerpt,
                )
            )
        return scenes_out, citations

    @staticmethod
    def _extract_query_entities(query: str, scenes: List[Scene]) -> Set[str]:
        q_low = query.lower()
        found: Set[str] = set()
        for sc in scenes:
            for ch in sc.characters:
                if ch.lower() in q_low and len(ch) >= 2:
                    found.add(ch.lower())
            for obj in sc.objects:
                if obj.lower() in q_low and len(obj) >= 3:
                    found.add(obj.lower())
            if sc.scene_id.lower() in q_low:
                found.add(sc.scene_id.lower())
        return found
