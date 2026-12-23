"""SQLite persistence layer for SceneWise with strict project isolation."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from backend.models import (
    ActivityEvent,
    AnalysisReport,
    CharacterProfile,
    ChatMessage,
    ContradictionItem,
    Episode,
    FindingStatus,
    ObjectProfile,
    OwnershipChange,
    Project,
    RAGCitation,
    ReviewStatus,
    Scene,
    SceneDialogueLine,
    SceneReference,
    Severity,
    utc_now_iso,
)

# Simple linguistic patterns for tracking explicit object transfers in source text
_TRANSFER_PATTERNS = [
    re.compile(
        r"\b(?P<from>[A-Z][a-z]+)\s+(?:gives|gave|hands|handed|passes|passed|sells|sold|lends|lent|returns|returned|leaves|left)\s+(?:his|her|their|the|a|an)?\s*(?P<obj>[a-zA-Z0-9\s\-]{2,32}?)\s+to\s+(?P<to>[A-Z][a-z]+)\b"
    ),
]


class Database:
    """Thread-safe SQLite repository enforcing strict per-project isolation."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=20, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE,
                    role TEXT DEFAULT 'Script Editor',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL DEFAULT 'local-user',
                    name TEXT NOT NULL,
                    series_title TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    genre TEXT DEFAULT 'Drama',
                    status TEXT DEFAULT 'Active',
                    is_demo INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS episodes (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    episode_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    processing_status TEXT DEFAULT 'Processed',
                    scene_count INTEGER DEFAULT 0,
                    character_count INTEGER DEFAULT 0,
                    object_count INTEGER DEFAULT 0,
                    uploaded_at TEXT NOT NULL,
                    raw_excerpt TEXT DEFAULT '',
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_episodes_project
                    ON episodes(project_id, episode_number);

                CREATE TABLE IF NOT EXISTS scenes (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    episode_id TEXT NOT NULL,
                    episode_number INTEGER NOT NULL,
                    scene_id TEXT NOT NULL,
                    scene_number INTEGER NOT NULL,
                    heading TEXT DEFAULT '',
                    location TEXT DEFAULT 'Unspecified Location',
                    time_of_day TEXT DEFAULT 'Unspecified',
                    timeline_marker TEXT DEFAULT '',
                    characters_json TEXT DEFAULT '[]',
                    objects_json TEXT DEFAULT '[]',
                    events_json TEXT DEFAULT '[]',
                    dialogue_json TEXT DEFAULT '[]',
                    raw_text TEXT DEFAULT '',
                    chunk_hash TEXT DEFAULT '',
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    FOREIGN KEY (episode_id) REFERENCES episodes(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_scenes_project_ep
                    ON scenes(project_id, episode_number, scene_number);

                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    query TEXT DEFAULT '',
                    episode_numbers_json TEXT DEFAULT '[]',
                    summary TEXT DEFAULT '',
                    analysis_mode TEXT DEFAULT 'live',
                    model_used TEXT DEFAULT '',
                    embedding_model TEXT DEFAULT '',
                    scenes_retrieved INTEGER DEFAULT 0,
                    total_contradictions INTEGER DEFAULT 0,
                    high_severity_count INTEGER DEFAULT 0,
                    notes_json TEXT DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_reports_project
                    ON reports(project_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS contradictions (
                    id TEXT PRIMARY KEY,
                    report_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    finding_status TEXT NOT NULL,
                    title TEXT DEFAULT '',
                    episode_numbers_json TEXT DEFAULT '[]',
                    scene_references_json TEXT DEFAULT '[]',
                    description TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    evidence_json TEXT DEFAULT '[]',
                    suggested_correction TEXT NOT NULL,
                    entities_involved_json TEXT DEFAULT '[]',
                    confidence_score REAL,
                    confidence_basis TEXT,
                    review_status TEXT DEFAULT 'Pending',
                    is_demo INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_contradictions_project
                    ON contradictions(project_id, severity, review_status);

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    citations_json TEXT DEFAULT '[]',
                    mode TEXT DEFAULT 'live',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_chat_project
                    ON chat_messages(project_id, created_at ASC);

                CREATE TABLE IF NOT EXISTS activity_log (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                );
                """
            )
            # Ensure default local user exists
            conn.execute(
                """
                INSERT OR IGNORE INTO users (id, name, email, role, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                ("local-user", "Studio Workspace", "editor@scenewise.local", "Showrunner & Script Editor", utc_now_iso()),
            )

    # ------------------------------------------------------------------ Users
    def get_user(self, user_id: str = "local-user") -> Dict[str, str]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            if row:
                return dict(row)
        return {"id": user_id, "name": "Studio Workspace", "email": "", "role": "Script Editor"}

    def update_user(self, name: str, email: str, role: str, user_id: str = "local-user") -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE users SET name = ?, email = ?, role = ? WHERE id = ?",
                (name.strip() or "Studio Workspace", email.strip(), role.strip() or "Script Editor", user_id),
            )

    # --------------------------------------------------------------- Projects
    def create_project(
        self,
        name: str,
        series_title: str = "",
        description: str = "",
        genre: str = "Drama",
        is_demo: bool = False,
        project_id: Optional[str] = None,
        owner_id: str = "local-user",
    ) -> Project:
        now = utc_now_iso()
        proj = Project(
            id=project_id or f"proj_{uuid.uuid4().hex[:10]}",
            owner_id=owner_id,
            name=name.strip(),
            series_title=series_title.strip() or name.strip(),
            description=description.strip(),
            genre=genre.strip() or "Drama",
            status="Demo Sample" if is_demo else "Active",
            is_demo=is_demo,
            created_at=now,
            updated_at=now,
        )
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO projects (id, owner_id, name, series_title, description, genre, status, is_demo, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    proj.id,
                    proj.owner_id,
                    proj.name,
                    proj.series_title,
                    proj.description,
                    proj.genre,
                    proj.status,
                    int(proj.is_demo),
                    proj.created_at,
                    proj.updated_at,
                ),
            )
        self.log_activity(proj.id, "project", f"Created project '{proj.name}'", proj.series_title)
        return proj

    def list_projects(self, owner_id: str = "local-user") -> List[Project]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM projects WHERE owner_id = ? ORDER BY updated_at DESC",
                (owner_id,),
            ).fetchall()
        return [self._row_to_project(r) for r in rows]

    def get_project(self, project_id: str) -> Optional[Project]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return self._row_to_project(row) if row else None

    def touch_project(self, project_id: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (utc_now_iso(), project_id),
            )

    def update_project(self, project_id: str, name: str, series_title: str, description: str, status: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE projects
                SET name = ?, series_title = ?, description = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (name.strip(), series_title.strip(), description.strip(), status.strip(), utc_now_iso(), project_id),
            )

    def delete_project(self, project_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM activity_log WHERE project_id = ?", (project_id,))
            conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def get_project_stats(self, project_id: Optional[str] = None) -> Dict[str, int]:
        with self._conn() as conn:
            if project_id:
                ep = conn.execute("SELECT COUNT(*) FROM episodes WHERE project_id = ?", (project_id,)).fetchone()[0]
                sc = conn.execute("SELECT COUNT(*) FROM scenes WHERE project_id = ?", (project_id,)).fetchone()[0]
                ct = conn.execute("SELECT COUNT(*) FROM contradictions WHERE project_id = ?", (project_id,)).fetchone()[0]
                hi = conn.execute(
                    "SELECT COUNT(*) FROM contradictions WHERE project_id = ? AND severity = ?",
                    (project_id, Severity.HIGH.value),
                ).fetchone()[0]
            else:
                ep = conn.execute("SELECT COUNT(*) FROM episodes").fetchone()[0]
                sc = conn.execute("SELECT COUNT(*) FROM scenes").fetchone()[0]
                ct = conn.execute("SELECT COUNT(*) FROM contradictions").fetchone()[0]
                hi = conn.execute(
                    "SELECT COUNT(*) FROM contradictions WHERE severity = ?",
                    (Severity.HIGH.value,),
                ).fetchone()[0]
        return {
            "episodes": int(ep),
            "scenes": int(sc),
            "contradictions": int(ct),
            "high_severity": int(hi),
        }

    # --------------------------------------------------------------- Episodes
    def episode_hash_exists(self, project_id: str, content_hash: str) -> Optional[Episode]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM episodes WHERE project_id = ? AND content_hash = ?",
                (project_id, content_hash),
            ).fetchone()
        return self._row_to_episode(row) if row else None

    def save_episode_and_scenes(self, episode: Episode, scenes: List[Scene]) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO episodes (
                    id, project_id, episode_number, title, filename, file_type,
                    file_size_bytes, content_hash, processing_status, scene_count,
                    character_count, object_count, uploaded_at, raw_excerpt
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode.id,
                    episode.project_id,
                    episode.episode_number,
                    episode.title,
                    episode.filename,
                    episode.file_type,
                    episode.file_size_bytes,
                    episode.content_hash,
                    episode.processing_status,
                    episode.scene_count,
                    episode.character_count,
                    episode.object_count,
                    episode.uploaded_at,
                    episode.raw_excerpt,
                ),
            )
            conn.execute("DELETE FROM scenes WHERE episode_id = ? AND project_id = ?", (episode.id, episode.project_id))
            for sc in scenes:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO scenes (
                        id, project_id, episode_id, episode_number, scene_id, scene_number,
                        heading, location, time_of_day, timeline_marker,
                        characters_json, objects_json, events_json, dialogue_json,
                        raw_text, chunk_hash
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sc.id,
                        sc.project_id,
                        sc.episode_id,
                        sc.episode_number,
                        sc.scene_id,
                        sc.scene_number,
                        sc.heading,
                        sc.location,
                        sc.time_of_day,
                        sc.timeline_marker,
                        json.dumps(sc.characters),
                        json.dumps(sc.objects),
                        json.dumps(sc.events),
                        json.dumps([d.model_dump() for d in sc.dialogue]),
                        sc.raw_text,
                        sc.chunk_hash,
                    ),
                )
        self.touch_project(episode.project_id)

    def list_episodes(self, project_id: Optional[str] = None) -> List[Episode]:
        with self._conn() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM episodes WHERE project_id = ? ORDER BY episode_number ASC, uploaded_at ASC",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM episodes ORDER BY project_id, episode_number ASC"
                ).fetchall()
        return [self._row_to_episode(r) for r in rows]

    def get_episode(self, episode_id: str, project_id: str) -> Optional[Episode]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM episodes WHERE id = ? AND project_id = ?",
                (episode_id, project_id),
            ).fetchone()
        return self._row_to_episode(row) if row else None

    def delete_episode(self, episode_id: str, project_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM scenes WHERE episode_id = ? AND project_id = ?", (episode_id, project_id))
            conn.execute("DELETE FROM episodes WHERE id = ? AND project_id = ?", (episode_id, project_id))
        self.touch_project(project_id)

    # ----------------------------------------------------------------- Scenes
    def list_scenes(
        self,
        project_id: str,
        episode_id: Optional[str] = None,
        episode_numbers: Optional[List[int]] = None,
    ) -> List[Scene]:
        query = "SELECT * FROM scenes WHERE project_id = ?"
        params: List[object] = [project_id]
        if episode_id:
            query += " AND episode_id = ?"
            params.append(episode_id)
        if episode_numbers:
            placeholders = ",".join("?" for _ in episode_numbers)
            query += f" AND episode_number IN ({placeholders})"
            params.extend(episode_numbers)
        query += " ORDER BY episode_number ASC, scene_number ASC"
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_scene(r) for r in rows]

    def get_scene_by_code(self, project_id: str, scene_id: str) -> Optional[Scene]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM scenes WHERE project_id = ? AND UPPER(scene_id) = UPPER(?)",
                (project_id, scene_id),
            ).fetchone()
        return self._row_to_scene(row) if row else None

    # -------------------------------------------------- Reports & Contradictions
    def save_report(self, report: AnalysisReport, contradictions: List[ContradictionItem]) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO reports (
                    id, project_id, title, category, query, episode_numbers_json,
                    summary, analysis_mode, model_used, embedding_model, scenes_retrieved,
                    total_contradictions, high_severity_count, notes_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.id,
                    report.project_id,
                    report.title,
                    report.category,
                    report.query,
                    json.dumps(report.episode_numbers),
                    report.summary,
                    report.analysis_mode,
                    report.model_used,
                    report.embedding_model,
                    report.scenes_retrieved,
                    report.total_contradictions,
                    report.high_severity_count,
                    json.dumps(report.notes),
                    report.created_at,
                ),
            )
            for item in contradictions:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO contradictions (
                        id, report_id, project_id, category, severity, finding_status,
                        title, episode_numbers_json, scene_references_json, description,
                        explanation, evidence_json, suggested_correction, entities_involved_json,
                        confidence_score, confidence_basis, review_status, is_demo, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.id,
                        report.id,
                        report.project_id,
                        item.category,
                        item.severity.value if isinstance(item.severity, Severity) else str(item.severity),
                        item.finding_status.value if isinstance(item.finding_status, FindingStatus) else str(item.finding_status),
                        item.title,
                        json.dumps(item.episode_numbers),
                        json.dumps([ref.model_dump() for ref in item.scene_references]),
                        item.description,
                        item.explanation,
                        json.dumps(item.evidence),
                        item.suggested_correction,
                        json.dumps(item.entities_involved),
                        item.confidence_score,
                        item.confidence_basis,
                        item.review_status.value if isinstance(item.review_status, ReviewStatus) else str(item.review_status),
                        int(item.is_demo),
                        item.created_at,
                    ),
                )
        self.touch_project(report.project_id)

    def list_reports(self, project_id: Optional[str] = None) -> List[AnalysisReport]:
        with self._conn() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM reports WHERE project_id = ? ORDER BY created_at DESC",
                    (project_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM reports ORDER BY created_at DESC").fetchall()
        return [self._row_to_report(r) for r in rows]

    def list_contradictions(
        self,
        project_id: Optional[str] = None,
        report_id: Optional[str] = None,
    ) -> List[ContradictionItem]:
        query = "SELECT * FROM contradictions WHERE 1=1"
        params: List[object] = []
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)
        if report_id:
            query += " AND report_id = ?"
            params.append(report_id)
        query += " ORDER BY created_at DESC"
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_contradiction(r) for r in rows]

    def update_contradiction_status(self, contradiction_id: str, project_id: str, status: ReviewStatus) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE contradictions SET review_status = ? WHERE id = ? AND project_id = ?",
                (status.value, contradiction_id, project_id),
            )
        self.log_activity(project_id, "review", f"Updated finding status → {status.value}", contradiction_id)

    def delete_report(self, report_id: str, project_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM contradictions WHERE report_id = ? AND project_id = ?", (report_id, project_id))
            conn.execute("DELETE FROM reports WHERE id = ? AND project_id = ?", (report_id, project_id))

    # ------------------------------------------------------------ Chat History
    def add_chat_message(self, msg: ChatMessage) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (id, project_id, role, content, citations_json, mode, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    msg.id,
                    msg.project_id,
                    msg.role,
                    msg.content,
                    json.dumps([c.model_dump() for c in msg.citations]),
                    msg.mode,
                    msg.created_at,
                ),
            )

    def list_chat_messages(self, project_id: str) -> List[ChatMessage]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE project_id = ? ORDER BY created_at ASC",
                (project_id,),
            ).fetchall()
        out: List[ChatMessage] = []
        for r in rows:
            cites = [RAGCitation(**c) for c in json.loads(r["citations_json"] or "[]")]
            out.append(
                ChatMessage(
                    id=r["id"],
                    project_id=r["project_id"],
                    role=r["role"],
                    content=r["content"],
                    citations=cites,
                    mode=r["mode"],
                    created_at=r["created_at"],
                )
            )
        return out

    def clear_chat_messages(self, project_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM chat_messages WHERE project_id = ?", (project_id,))

    # ------------------------------------------------------------ Activity Log
    def log_activity(self, project_id: str, event_type: str, title: str, detail: str = "") -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO activity_log (id, project_id, event_type, title, detail, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (f"act_{uuid.uuid4().hex[:10]}", project_id, event_type, title, detail, utc_now_iso()),
            )

    def list_activity(self, project_id: Optional[str] = None, limit: int = 12) -> List[ActivityEvent]:
        with self._conn() as conn:
            if project_id:
                rows = conn.execute(
                    "SELECT * FROM activity_log WHERE project_id = ? ORDER BY created_at DESC LIMIT ?",
                    (project_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [ActivityEvent(**dict(r)) for r in rows]

    # --------------------------------------------------- Character & Object Aggregation
    def build_character_profiles(self, project_id: str) -> List[CharacterProfile]:
        scenes = self.list_scenes(project_id)
        if not scenes:
            return []
        char_map: Dict[str, dict] = {}
        co_occurrence: Dict[str, Counter] = defaultdict(Counter)

        for sc in scenes:
            unique_chars = []
            for ch in sc.characters:
                name = ch.strip()
                if name and name not in unique_chars:
                    unique_chars.append(name)
            for name in unique_chars:
                entry = char_map.setdefault(
                    name,
                    {
                        "episodes": set(),
                        "scene_ids": [],
                        "events": [],
                        "facts": [],
                        "dialogue": [],
                        "first": sc.scene_id,
                    },
                )
                entry["episodes"].add(sc.episode_number)
                entry["scene_ids"].append(sc.scene_id)
                for ev in sc.events:
                    if name.lower() in ev.lower() and ev not in entry["events"]:
                        entry["events"].append(ev)
                for other in unique_chars:
                    if other != name:
                        co_occurrence[name][other] += 1
            for d in sc.dialogue:
                cname = d.character.strip()
                if cname in char_map and len(char_map[cname]["dialogue"]) < 8:
                    char_map[cname]["dialogue"].append(
                        {"episode": sc.episode_number, "scene_id": sc.scene_id, "line": d.line}
                    )
                    low = d.line.lower()
                    if any(k in low for k in ("know", "secret", "told", "promised", "gave", "found", "never", "remember", "saw")):
                        fact = f"[{sc.scene_id}] {cname}: \"{d.line[:140]}\""
                        if fact not in char_map[cname]["facts"] and len(char_map[cname]["facts"]) < 10:
                            char_map[cname]["facts"].append(fact)

        profiles: List[CharacterProfile] = []
        for name, data in sorted(char_map.items(), key=lambda x: (-len(x[1]["scene_ids"]), x[0])):
            eps = sorted(data["episodes"])
            desc = (
                f"Appears in {len(data['scene_ids'])} scene(s) across "
                f"{len(eps)} episode(s) ({', '.join(f'EP{e:02d}' for e in eps)})."
            )
            profiles.append(
                CharacterProfile(
                    name=name,
                    description=desc,
                    first_appearance=data["first"],
                    total_appearances=len(data["scene_ids"]),
                    episodes=eps,
                    scene_ids=data["scene_ids"],
                    relationships=dict(co_occurrence[name].most_common(12)),
                    known_facts=data["facts"],
                    important_events=data["events"][:10],
                    dialogue_samples=data["dialogue"],
                )
            )
        return profiles

    def build_object_profiles(self, project_id: str) -> List[ObjectProfile]:
        scenes = self.list_scenes(project_id)
        contradictions = self.list_contradictions(project_id)
        if not scenes:
            return []

        obj_map: Dict[str, dict] = {}
        for sc in scenes:
            for raw_obj in sc.objects:
                obj = raw_obj.strip()
                if not obj:
                    continue
                entry = obj_map.setdefault(
                    obj,
                    {
                        "episodes": set(),
                        "scene_ids": [],
                        "first": sc.scene_id,
                        "last": sc.scene_id,
                        "changes": [],
                        "current_owner": "Unspecified",
                        "previous_owner": "None recorded",
                    },
                )
                entry["episodes"].add(sc.episode_number)
                if sc.scene_id not in entry["scene_ids"]:
                    entry["scene_ids"].append(sc.scene_id)
                entry["last"] = sc.scene_id

            # Detect explicit ownership transfers mentioned in scene raw text
            for pat in _TRANSFER_PATTERNS:
                for m in pat.finditer(sc.raw_text):
                    from_owner = m.group("from").strip()
                    to_owner = m.group("to").strip()
                    phrase_obj = m.group("obj").strip().lower()
                    for obj_name, entry in obj_map.items():
                        if obj_name.lower() in phrase_obj or phrase_obj in obj_name.lower():
                            snippet = m.group(0).strip()
                            if entry["current_owner"] != to_owner:
                                entry["previous_owner"] = entry["current_owner"] if entry["current_owner"] != "Unspecified" else from_owner
                                entry["current_owner"] = to_owner
                            entry["changes"].append(
                                OwnershipChange(
                                    episode_number=sc.episode_number,
                                    scene_id=sc.scene_id,
                                    from_owner=from_owner,
                                    to_owner=to_owner,
                                    action="Transferred",
                                    excerpt=snippet,
                                )
                            )

        # Also check contradiction records to flag objects with detected issues
        profiles: List[ObjectProfile] = []
        for obj_name, data in sorted(obj_map.items(), key=lambda x: (-len(x[1]["scene_ids"]), x[0])):
            related_issues = [
                c
                for c in contradictions
                if "object" in c.category.lower()
                and (
                    obj_name.lower() in " ".join(c.entities_involved).lower()
                    or obj_name.lower() in c.description.lower()
                    or obj_name.lower() in c.title.lower()
                )
            ]
            has_conflict = bool(related_issues)
            note = related_issues[0].title or related_issues[0].description[:140] if related_issues else ""
            profiles.append(
                ObjectProfile(
                    name=obj_name,
                    first_appearance=data["first"],
                    last_appearance=data["last"],
                    current_owner=data["current_owner"],
                    previous_owner=data["previous_owner"],
                    episodes=sorted(data["episodes"]),
                    scene_ids=data["scene_ids"],
                    ownership_changes=data["changes"],
                    has_potential_conflict=has_conflict,
                    conflict_note=note,
                )
            )
        return profiles

    # ------------------------------------------------------------ Reset / Wipe
    def reset_database(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                DELETE FROM chat_messages;
                DELETE FROM contradictions;
                DELETE FROM reports;
                DELETE FROM scenes;
                DELETE FROM episodes;
                DELETE FROM activity_log;
                DELETE FROM projects;
                """
            )

    # ---------------------------------------------------------- Row Converters
    @staticmethod
    def _row_to_project(r: sqlite3.Row) -> Project:
        return Project(
            id=r["id"],
            owner_id=r["owner_id"],
            name=r["name"],
            series_title=r["series_title"] or "",
            description=r["description"] or "",
            genre=r["genre"] or "Drama",
            status=r["status"] or "Active",
            is_demo=bool(r["is_demo"]),
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )

    @staticmethod
    def _row_to_episode(r: sqlite3.Row) -> Episode:
        return Episode(
            id=r["id"],
            project_id=r["project_id"],
            episode_number=int(r["episode_number"]),
            title=r["title"],
            filename=r["filename"],
            file_type=r["file_type"],
            file_size_bytes=int(r["file_size_bytes"]),
            content_hash=r["content_hash"],
            processing_status=r["processing_status"],
            scene_count=int(r["scene_count"]),
            character_count=int(r["character_count"]),
            object_count=int(r["object_count"]),
            uploaded_at=r["uploaded_at"],
            raw_excerpt=r["raw_excerpt"] or "",
        )

    @staticmethod
    def _row_to_scene(r: sqlite3.Row) -> Scene:
        return Scene(
            id=r["id"],
            project_id=r["project_id"],
            episode_id=r["episode_id"],
            episode_number=int(r["episode_number"]),
            scene_id=r["scene_id"],
            scene_number=int(r["scene_number"]),
            heading=r["heading"] or "",
            location=r["location"] or "Unspecified Location",
            time_of_day=r["time_of_day"] or "Unspecified",
            timeline_marker=r["timeline_marker"] or "",
            characters=json.loads(r["characters_json"] or "[]"),
            objects=json.loads(r["objects_json"] or "[]"),
            events=json.loads(r["events_json"] or "[]"),
            dialogue=[SceneDialogueLine(**d) for d in json.loads(r["dialogue_json"] or "[]")],
            raw_text=r["raw_text"] or "",
            chunk_hash=r["chunk_hash"] or "",
        )

    @staticmethod
    def _row_to_report(r: sqlite3.Row) -> AnalysisReport:
        return AnalysisReport(
            id=r["id"],
            project_id=r["project_id"],
            title=r["title"],
            category=r["category"],
            query=r["query"] or "",
            episode_numbers=json.loads(r["episode_numbers_json"] or "[]"),
            summary=r["summary"] or "",
            analysis_mode=r["analysis_mode"] or "live",
            model_used=r["model_used"] or "",
            embedding_model=r["embedding_model"] or "",
            scenes_retrieved=int(r["scenes_retrieved"]),
            total_contradictions=int(r["total_contradictions"]),
            high_severity_count=int(r["high_severity_count"]),
            notes=json.loads(r["notes_json"] or "[]"),
            created_at=r["created_at"],
        )

    @staticmethod
    def _row_to_contradiction(r: sqlite3.Row) -> ContradictionItem:
        refs = [SceneReference(**x) for x in json.loads(r["scene_references_json"] or "[]")]
        sev_raw = r["severity"]
        try:
            sev = Severity(sev_raw)
        except ValueError:
            sev = Severity.MEDIUM
        st_raw = r["finding_status"]
        try:
            fstat = FindingStatus(st_raw)
        except ValueError:
            fstat = FindingStatus.POSSIBLE
        rev_raw = r["review_status"]
        try:
            rstat = ReviewStatus(rev_raw)
        except ValueError:
            rstat = ReviewStatus.PENDING

        return ContradictionItem(
            id=r["id"],
            report_id=r["report_id"],
            project_id=r["project_id"],
            category=r["category"],
            severity=sev,
            finding_status=fstat,
            title=r["title"] or "",
            episode_numbers=json.loads(r["episode_numbers_json"] or "[]"),
            scene_references=refs,
            description=r["description"],
            explanation=r["explanation"],
            evidence=json.loads(r["evidence_json"] or "[]"),
            suggested_correction=r["suggested_correction"],
            entities_involved=json.loads(r["entities_involved_json"] or "[]"),
            confidence_score=r["confidence_score"],
            confidence_basis=r["confidence_basis"],
            review_status=rstat,
            is_demo=bool(r["is_demo"]),
            created_at=r["created_at"],
        )
