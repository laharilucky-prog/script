"""High-level SceneWise RAG orchestrator connecting SQLite, Qdrant, Embeddings, and Gemini."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional, Tuple

from backend.config import AppConfig
from backend.contradiction_detector import ContradictionDetector
from backend.data_processor import ScriptProcessingError, process_script_file
from backend.database import Database
from backend.embeddings import EmbeddingService
from backend.models import (
    AnalysisReport,
    ChatMessage,
    ContradictionItem,
    Episode,
    RAGCitation,
    Severity,
    SystemHealth,
    utc_now_iso,
)
from backend.retrieval import HybridRetriever
from backend.sample_data import seed_demo_project
from backend.vector_store import VectorStoreManager


class SceneWiseService:
    """Single clean facade used by the Streamlit frontend."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.db = Database(config.sqlite_path)
        self.embeddings = EmbeddingService(config)
        self.vector_store = VectorStoreManager(config, self.embeddings)
        self.retriever = HybridRetriever(self.db, self.vector_store)
        self.detector = ContradictionDetector(config)

    def ensure_demo_seed(self) -> None:
        if self.config.allow_demo_mode and not self.db.list_projects():
            seed_demo_project(self.db, self.vector_store)

    def get_health(self) -> SystemHealth:
        emb_backend, emb_ready, emb_detail = self.embeddings.status()
        return SystemHealth(
            gemini_configured=self.config.has_gemini_key,
            gemini_model=self.config.gemini_model,
            qdrant_mode=self.vector_store.mode,
            qdrant_ready=self.vector_store.ready,
            qdrant_detail=self.vector_store.detail,
            embedding_model=self.config.embedding_model,
            embedding_backend=emb_backend,
            embedding_ready=emb_ready,
            embedding_detail=emb_detail,
            sqlite_ready=self.config.sqlite_path.exists(),
            demo_mode_active=not self.config.has_gemini_key,
        )

    def ingest_script(
        self,
        project_id: str,
        filename: str,
        data: bytes,
        episode_number: Optional[int] = None,
        episode_title: str = "",
    ) -> Tuple[Optional[Episode], Dict]:
        """Validate, deduplicate, persist, and vector-index one uploaded script."""
        ep, scenes = process_script_file(
            project_id=project_id,
            filename=filename,
            data=data,
            episode_number=episode_number,
            episode_title=episode_title,
            max_bytes=self.config.max_upload_bytes,
        )

        existing = self.db.episode_hash_exists(project_id, ep.content_hash)
        if existing:
            return existing, {
                "status": "duplicate",
                "message": f"'{filename}' is already indexed in this project as EP{existing.episode_number:02d} ({existing.title}). Skipped duplicate indexing.",
                "scenes": existing.scene_count,
                "characters": existing.character_count,
                "objects": existing.object_count,
                "indexed_vectors": 0,
            }

        self.db.save_episode_and_scenes(ep, scenes)
        indexed, idx_msg = self.vector_store.index_scenes(scenes)
        self.db.log_activity(
            project_id,
            "upload",
            f"Uploaded EP{ep.episode_number:02d}: {ep.title}",
            f"{ep.scene_count} scene(s), {ep.character_count} character(s), {ep.object_count} object(s)",
        )
        return ep, {
            "status": "processed",
            "message": idx_msg,
            "scenes": ep.scene_count,
            "characters": ep.character_count,
            "objects": ep.object_count,
            "indexed_vectors": indexed,
        }

    def reindex_episode(self, project_id: str, episode_id: str) -> str:
        scenes = self.db.list_scenes(project_id, episode_id=episode_id)
        if not scenes:
            return "No scenes found for this episode."
        self.vector_store.delete_episode(project_id, episode_id)
        indexed, msg = self.vector_store.index_scenes(scenes)
        self.db.log_activity(project_id, "upload", f"Reprocessed episode {episode_id}", msg)
        return f"Re-indexed {indexed} scene vector(s). {msg}"

    def delete_episode(self, project_id: str, episode_id: str) -> None:
        ep = self.db.get_episode(episode_id, project_id)
        self.vector_store.delete_episode(project_id, episode_id)
        self.db.delete_episode(episode_id, project_id)
        if ep:
            self.db.log_activity(project_id, "upload", f"Deleted EP{ep.episode_number:02d}: {ep.title}", ep.filename)

    def delete_project(self, project_id: str) -> None:
        self.vector_store.delete_project(project_id)
        self.db.delete_project(project_id)

    def run_analysis(
        self,
        project_id: str,
        category: str,
        episode_numbers: Optional[List[int]] = None,
        query: str = "",
        top_k: int = 18,
    ) -> Tuple[AnalysisReport, List[ContradictionItem]]:
        project = self.db.get_project(project_id)
        if project is None:
            raise ValueError("Selected project no longer exists.")

        retrieval_query = query.strip() or f"{category} continuity across episodes characters objects timeline dialogue"
        scenes, citations = self.retriever.retrieve(
            project_id=project_id,
            query=retrieval_query,
            top_k=top_k,
            episode_numbers=episode_numbers,
            cross_episode_expand=True,  # Always retrieve cross-episode evidence!
        )

        report_id = f"rpt_{uuid.uuid4().hex[:10]}"
        summary, contradictions, notes, mode, model_used = self.detector.analyze(
            project_id=project_id,
            report_id=report_id,
            category=category,
            scenes=scenes,
            citations=citations,
            user_query=query,
            is_demo_project=project.is_demo,
        )

        eps_used = sorted({sc.episode_number for sc in scenes})
        report = AnalysisReport(
            id=report_id,
            project_id=project_id,
            title=f"{category}" + (f" — \"{query[:40]}...\"" if len(query) > 40 else (f" — \"{query}\"" if query else "")),
            category=category,
            query=query.strip(),
            episode_numbers=episode_numbers or eps_used,
            summary=summary,
            analysis_mode=mode,
            model_used=model_used,
            embedding_model=self.config.embedding_model,
            scenes_retrieved=len(scenes),
            total_contradictions=len(contradictions),
            high_severity_count=sum(1 for c in contradictions if c.severity == Severity.HIGH),
            notes=notes,
            created_at=utc_now_iso(),
        )
        self.db.save_report(report, contradictions)
        self.db.log_activity(
            project_id,
            "analysis",
            f"Ran {category} ({mode.upper()})",
            f"{len(contradictions)} finding(s) across {len(scenes)} scene(s)",
        )
        return report, contradictions

    def ask_story(self, project_id: str, question: str) -> ChatMessage:
        """Answer a natural-language question using multi-episode RAG + Gemini 2.5 Flash."""
        clean_q = question.strip()
        user_msg = ChatMessage(
            id=f"msg_{uuid.uuid4().hex[:10]}",
            project_id=project_id,
            role="user",
            content=clean_q,
            mode="live" if self.config.has_gemini_key else "demo",
        )
        self.db.add_chat_message(user_msg)

        scenes, citations = self.retriever.retrieve(
            project_id=project_id,
            query=clean_q,
            top_k=10,
            cross_episode_expand=True,
        )

        if not scenes:
            reply = ChatMessage(
                id=f"msg_{uuid.uuid4().hex[:10]}",
                project_id=project_id,
                role="assistant",
                content="This project has no uploaded script scenes yet. Head to **Upload Scripts** to process an episode first.",
                citations=[],
                mode="live" if self.config.has_gemini_key else "demo",
            )
            self.db.add_chat_message(reply)
            return reply

        if self.config.has_gemini_key:
            answer_text = self._ask_gemini(clean_q, scenes)
            mode = "live"
        else:
            answer_text = self._ask_demo_rag_summary(clean_q, scenes, citations)
            mode = "demo"

        reply = ChatMessage(
            id=f"msg_{uuid.uuid4().hex[:10]}",
            project_id=project_id,
            role="assistant",
            content=answer_text,
            citations=citations[:6],
            mode=mode,
        )
        self.db.add_chat_message(reply)
        return reply

    def _ask_gemini(self, question: str, scenes) -> str:
        from google import genai
        from google.genai import types

        context = "\n\n".join(
            f"[EP{sc.episode_number:02d} · {sc.scene_id} · {sc.location}"
            + (f" · Timeline: {sc.timeline_marker}" if sc.timeline_marker else "")
            + f"]\n{sc.raw_text}"
            for sc in scenes
        )
        sys_prompt = (
            "You are SceneWise, an AI script continuity assistant. Answer strictly from the provided screenplay "
            "excerpts. Always cite exact scene IDs (e.g., EP02-SC01) and episode numbers. Distinguish confirmed facts "
            "from possible inconsistencies or missing evidence. Never invent dates, events, or motives."
        )
        client = genai.Client(api_key=self.config.gemini_api_key)
        resp = client.models.generate_content(
            model=self.config.gemini_model,
            contents=f"Question: {question}\n\nRetrieved Script Context:\n{context}",
            config=types.GenerateContentConfig(system_instruction=sys_prompt, temperature=0.2),
        )
        return (getattr(resp, "text", None) or "No response generated by Gemini.").strip()

    @staticmethod
    def _ask_demo_rag_summary(question: str, scenes, citations: List[RAGCitation]) -> str:
        top_refs = [f"**{c.scene_id}** (EP{c.episode_number:02d}, *{c.location}*)" for c in citations[:4]]
        snippets = []
        for sc in scenes[:3]:
            preview = sc.raw_text.replace("\n", " ").strip()[:180]
            snippets.append(f"- **EP{sc.episode_number:02d} · {sc.scene_id}**: {preview}...")
        return (
            "**[DEMO MODE — Retrieval Preview]** No `GEMINI_API_KEY` is configured, so this reply summarizes the "
            "exact scenes retrieved by SceneWise's RAG pipeline without calling Gemini 2.5 Flash.\n\n"
            f"For your question *\"{question}\"*, the most relevant cross-episode scenes are: "
            + ", ".join(top_refs)
            + ".\n\n"
            + "\n".join(snippets)
            + "\n\nAdd your `GEMINI_API_KEY` in **Settings** or `.env` to receive synthesized AI answers grounded in these scenes."
        )
