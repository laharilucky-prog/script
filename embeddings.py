"""Embedding provider supporting BAAI/bge-small-en-v1.5 via Hugging Face or FastEmbed.

Falls back cleanly to deterministic TF-IDF-style hashed embeddings only when
neural embedding runtimes are unavailable, and explicitly reports the active
backend in system health so the UI is always honest.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import List, Tuple

from backend.config import AppConfig

DEFAULT_DIM = 384
_TOKEN_RE = re.compile(r"[a-zA-Z0-9']+")


class EmbeddingService:
    """Unified wrapper around BAAI/bge-small-en-v1.5 with LlamaIndex integration."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.model_name = config.embedding_model
        self.backend_name = "uninitialized"
        self.ready = False
        self.detail = "Not initialized"
        self.dimension = DEFAULT_DIM
        self._embed_model = None
        self._fastembed_model = None

    def initialize(self) -> None:
        if self._embed_model is not None or self._fastembed_model is not None or self.backend_name == "lexical-fallback":
            return

        pref = self.config.embedding_backend
        # 1. Try HuggingFaceEmbedding via LlamaIndex if explicitly requested or auto
        if pref in {"huggingface", "hf"}:
            if self._try_hf():
                return
        # 2. Try FastEmbed ONNX (runs BAAI/bge-small-en-v1.5 natively, fast & lightweight)
        if pref in {"auto", "fastembed"}:
            if self._try_fastembed():
                return
            if pref == "auto" and self._try_hf():
                return
        # 3. Try HF fallback if not tried
        if pref == "fastembed" and self._try_hf():
            return

        # 4. Graceful offline lexical vector fallback (clearly reported)
        self.backend_name = "lexical-fallback"
        self.ready = False
        self.dimension = DEFAULT_DIM
        self.detail = (
            "Neural embedding model unavailable offline; using lightweight local "
            "hashing vectors (install fastembed or sentence-transformers for BGE-small)."
        )

    def _try_hf(self) -> bool:
        try:
            from llama_index.embeddings.huggingface import HuggingFaceEmbedding

            model = HuggingFaceEmbedding(model_name=self.model_name)
            vec = model.get_text_embedding("SceneWise health check")
            self._embed_model = model
            self.dimension = len(vec)
            self.backend_name = "huggingface"
            self.ready = True
            self.detail = f"Loaded {self.model_name} via HuggingFaceEmbedding ({self.dimension}d)."
            return True
        except Exception:
            return False

    def _try_fastembed(self) -> bool:
        try:
            from fastembed import TextEmbedding

            # Only initialize cleanly if fastembed model can load
            model = TextEmbedding(model_name=self.model_name)
            vec = list(model.embed(["SceneWise health check"]))[0]
            self._fastembed_model = model
            self.dimension = len(vec)
            self.backend_name = "fastembed"
            self.ready = True
            self.detail = f"Loaded {self.model_name} via FastEmbed ONNX ({self.dimension}d)."
            return True
        except Exception as exc:
            self.detail = f"FastEmbed unavailable: {exc}"
            return False

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        self.initialize()
        if not texts:
            return []
        if self._fastembed_model is not None:
            return [list(map(float, v)) for v in self._fastembed_model.embed(texts)]
        if self._embed_model is not None:
            return [list(map(float, self._embed_model.get_text_embedding(t))) for t in texts]
        return [_hash_embed(t, self.dimension) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        self.initialize()
        if self._fastembed_model is not None:
            return list(map(float, list(self._fastembed_model.embed([query]))[0]))
        if self._embed_model is not None:
            return list(map(float, self._embed_model.get_query_embedding(query)))
        return _hash_embed(query, self.dimension)

    def get_llama_index_embed_model(self):
        """Return LlamaIndex BaseEmbedding when available for LlamaIndex pipelines."""
        self.initialize()
        if self._embed_model is not None:
            return self._embed_model
        if self._fastembed_model is not None:
            try:
                from llama_index.embeddings.fastembed import FastEmbedEmbedding

                return FastEmbedEmbedding(model_name=self.model_name)
            except Exception:
                return None
        return None

    def status(self) -> Tuple[str, bool, str]:
        self.initialize()
        return self.backend_name, self.ready, self.detail


def _hash_embed(text: str, dim: int = DEFAULT_DIM) -> List[float]:
    """Deterministic L2-normalized feature-hashing vector fallback."""
    vec = [0.0] * dim
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec
    # Unigrams + bigrams capture phrases like "blue car"
    features = tokens + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        h = hashlib.md5(feat.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        sign = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]
