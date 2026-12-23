"""Persistent Qdrant vector store with project isolation and deduplication."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional, Tuple

from backend.config import AppConfig
from backend.data_processor import scene_to_embedding_text
from backend.embeddings import EmbeddingService
from backend.models import Scene


def deterministic_point_id(project_id: str, episode_id: str, scene_id: str, chunk_hash: str) -> str:
    """Create a deterministic UUID so re-uploading the same scene never duplicates vectors."""
    seed = f"scenewise::{project_id}::{episode_id}::{scene_id}::{chunk_hash}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, seed))


class VectorStoreManager:
    """Manages persistent Qdrant collection with strict per-project metadata isolation."""

    def __init__(self, config: AppConfig, embeddings: EmbeddingService):
        self.config = config
        self.embeddings = embeddings
        self.client = None
        self.mode = "uninitialized"
        self.ready = False
        self.detail = "Not initialized"
        self._connect()

    def _connect(self) -> None:
        try:
            from qdrant_client import QdrantClient
        except ImportError:
            self.mode = "fallback"
            self.ready = False
            self.detail = "qdrant-client not installed; semantic search falls back to SQLite entity retrieval."
            return

        try:
            if self.config.uses_remote_qdrant:
                self.client = QdrantClient(
                    url=self.config.qdrant_url,
                    api_key=self.config.qdrant_api_key or None,
                    timeout=15,
                )
                self.mode = "remote"
                self.detail = f"Connected to remote Qdrant ({self.config.qdrant_url})."
            else:
                self.config.qdrant_path.mkdir(parents=True, exist_ok=True)
                self.client = QdrantClient(path=str(self.config.qdrant_path))
                self.mode = "local"
                self.detail = f"Persistent local Qdrant at {self.config.qdrant_path.name}."
            self.ready = True
        except Exception as exc:
            self.client = None
            self.mode = "fallback"
            self.ready = False
            self.detail = f"Qdrant connection unavailable ({exc}); using SQLite fallback retrieval."

    def ensure_collection(self, vector_size: Optional[int] = None) -> bool:
        if not self.ready or self.client is None:
            return False
        from qdrant_client.models import Distance, VectorParams

        name = self.config.qdrant_collection
        dim = vector_size or self.embeddings.dimension
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if name not in collections:
                self.client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
                )
            return True
        except Exception as exc:
            self.detail = f"Qdrant collection error: {exc}"
            return False

    def index_scenes(self, scenes: List[Scene]) -> Tuple[int, str]:
        """Embed and upsert scenes into Qdrant; returns (count_indexed, status_message)."""
        if not scenes:
            return 0, "No scenes to index."
        if not self.ready or self.client is None:
            return 0, f"Skipped Qdrant indexing ({self.detail})."

        texts = [scene_to_embedding_text(sc) for sc in scenes]
        vectors = self.embeddings.embed_texts(texts)
        if not vectors or not self.ensure_collection(len(vectors[0])):
            return 0, f"Could not prepare Qdrant collection ({self.detail})."

        from qdrant_client.models import PointStruct

        points: List[PointStruct] = []
        for sc, text, vec in zip(scenes, texts, vectors):
            pid = deterministic_point_id(sc.project_id, sc.episode_id, sc.scene_id, sc.chunk_hash)
            payload = {
                "project_id": sc.project_id,
                "episode_id": sc.episode_id,
                "episode_number": sc.episode_number,
                "scene_db_id": sc.id,
                "scene_id": sc.scene_id,
                "scene_number": sc.scene_number,
                "location": sc.location,
                "time_of_day": sc.time_of_day,
                "timeline_marker": sc.timeline_marker,
                "characters": sc.characters,
                "objects": sc.objects,
                "events": sc.events,
                "text": text,
                "chunk_hash": sc.chunk_hash,
            }
            points.append(PointStruct(id=pid, vector=vec, payload=payload))

        self.client.upsert(collection_name=self.config.qdrant_collection, points=points, wait=True)
        return len(points), f"Indexed {len(points)} scene(s) into Qdrant ({self.mode})."

    def search(
        self,
        project_id: str,
        query: str,
        top_k: int = 8,
        episode_numbers: Optional[List[int]] = None,
    ) -> List[Dict]:
        """Semantic search strictly filtered by project_id (and optional episode_numbers)."""
        if not self.ready or self.client is None:
            return []
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if self.config.qdrant_collection not in collections:
                return []
            from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue

            must_conditions = [FieldCondition(key="project_id", match=MatchValue(value=project_id))]
            if episode_numbers:
                must_conditions.append(
                    FieldCondition(key="episode_number", match=MatchAny(any=list(episode_numbers)))
                )
            q_filter = Filter(must=must_conditions)
            q_vec = self.embeddings.embed_query(query)

            # Support both newer qdrant-client query_points and legacy search API
            if hasattr(self.client, "query_points"):
                resp = self.client.query_points(
                    collection_name=self.config.qdrant_collection,
                    query=q_vec,
                    query_filter=q_filter,
                    limit=top_k,
                    with_payload=True,
                )
                hits = resp.points
            else:
                hits = self.client.search(
                    collection_name=self.config.qdrant_collection,
                    query_vector=q_vec,
                    query_filter=q_filter,
                    limit=top_k,
                    with_payload=True,
                )

            results: List[Dict] = []
            for h in hits:
                payload = dict(h.payload or {})
                # Double-check project isolation defensively
                if payload.get("project_id") != project_id:
                    continue
                results.append(
                    {
                        "score": float(h.score) if h.score is not None else 0.0,
                        "payload": payload,
                    }
                )
            return results
        except Exception as exc:
            self.detail = f"Qdrant search warning: {exc}"
            return []

    def delete_episode(self, project_id: str, episode_id: str) -> None:
        if not self.ready or self.client is None:
            return
        try:
            from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue

            self.client.delete(
                collection_name=self.config.qdrant_collection,
                points_selector=FilterSelector(
                    filter=Filter(
                        must=[
                            FieldCondition(key="project_id", match=MatchValue(value=project_id)),
                            FieldCondition(key="episode_id", match=MatchValue(value=episode_id)),
                        ]
                    )
                ),
            )
        except Exception:
            pass

    def delete_project(self, project_id: str) -> None:
        if not self.ready or self.client is None:
            return
        try:
            from qdrant_client.models import FieldCondition, Filter, FilterSelector, MatchValue

            self.client.delete(
                collection_name=self.config.qdrant_collection,
                points_selector=FilterSelector(
                    filter=Filter(must=[FieldCondition(key="project_id", match=MatchValue(value=project_id))])
                ),
            )
        except Exception:
            pass

    def get_llama_index_vector_store(self):
        """Return LlamaIndex QdrantVectorStore handle when llama-index integration is installed."""
        if not self.ready or self.client is None:
            return None
        try:
            from llama_index.vector_stores.qdrant import QdrantVectorStore

            return QdrantVectorStore(client=self.client, collection_name=self.config.qdrant_collection)
        except Exception:
            return None

    def count_project_points(self, project_id: str) -> int:
        if not self.ready or self.client is None:
            return 0
        try:
            collections = [c.name for c in self.client.get_collections().collections]
            if self.config.qdrant_collection not in collections:
                return 0
            from qdrant_client.models import FieldCondition, Filter, MatchValue

            res = self.client.count(
                collection_name=self.config.qdrant_collection,
                count_filter=Filter(must=[FieldCondition(key="project_id", match=MatchValue(value=project_id))]),
                exact=True,
            )
            return int(res.count)
        except Exception:
            return 0
