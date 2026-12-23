"""Configuration management for SceneWise.

Loads settings from environment variables / `.env` while keeping secrets
out of frontend rendering and source control.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
SAMPLE_SCRIPTS_DIR = DATA_DIR / "sample_scripts"

load_dotenv(BASE_DIR / ".env", override=False)


def _ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)


_ensure_dirs()


@dataclass(frozen=True)
class AppConfig:
    gemini_api_key: str
    gemini_model: str
    qdrant_url: str
    qdrant_api_key: str
    qdrant_path: Path
    qdrant_collection: str
    embedding_model: str
    embedding_backend: str
    sqlite_path: Path
    max_upload_mb: int
    allow_demo_mode: bool

    @property
    def has_gemini_key(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def uses_remote_qdrant(self) -> bool:
        return bool(self.qdrant_url and self.qdrant_url.strip())


def _resolve_path(raw: str, default: Path) -> Path:
    if not raw or not raw.strip():
        return default
    p = Path(raw.strip())
    return p if p.is_absolute() else (BASE_DIR / p).resolve()


def load_config(gemini_key_override: Optional[str] = None) -> AppConfig:
    """Load runtime config; supports an ephemeral in-memory session key override."""
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    active_key = (gemini_key_override or "").strip() or env_key
    allow_demo = os.getenv("ALLOW_DEMO_MODE", "true").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    try:
        max_mb = max(1, min(100, int(os.getenv("MAX_UPLOAD_MB", "20"))))
    except ValueError:
        max_mb = 20

    return AppConfig(
        gemini_api_key=active_key,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        or "gemini-2.5-flash",
        qdrant_url=os.getenv("QDRANT_URL", "").strip(),
        qdrant_api_key=os.getenv("QDRANT_API_KEY", "").strip(),
        qdrant_path=_resolve_path(
            os.getenv("QDRANT_PATH", ""), DATA_DIR / "qdrant_db"
        ),
        qdrant_collection=os.getenv("QDRANT_COLLECTION", "scenewise_scenes").strip()
        or "scenewise_scenes",
        embedding_model=os.getenv(
            "EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"
        ).strip()
        or "BAAI/bge-small-en-v1.5",
        embedding_backend=os.getenv("EMBEDDING_BACKEND", "auto").strip().lower()
        or "auto",
        sqlite_path=_resolve_path(
            os.getenv("SQLITE_PATH", ""), DATA_DIR / "scenewise.db"
        ),
        max_upload_mb=max_mb,
        allow_demo_mode=allow_demo,
    )


def mask_secret(value: str) -> str:
    """Safely mask a secret value for status displays."""
    if not value:
        return "Not configured"
    if len(value) <= 8:
        return "••••••••"
    return f"{value[:4]}••••••••{value[-4:]}"
