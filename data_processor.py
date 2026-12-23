"""Script ingestion, validation, scene extraction, and metadata chunking.

Supports JSON, TXT, PDF, and DOCX uploads with SHA-256 deduplication and
strict extraction rules (never invents timestamps or missing facts).
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from backend.models import Episode, Scene, SceneDialogueLine, utc_now_iso

ALLOWED_EXTENSIONS = {"json", "txt", "pdf", "docx"}

_SLUGLINE_RE = re.compile(
    r"^\s*(?:SCENE\s+\d+[\s:\-\.]*)?(?P<int_ext>INT\.?|EXT\.?|INT/EXT\.?|I/E\.?)\s+(?P<loc>.+?)(?:\s+[\-–—]\s+(?P<tod>[A-Za-z0-9\s/]+))?\s*$",
    re.IGNORECASE,
)
_SCENE_HEADER_RE = re.compile(r"^\s*(?:===\s*)?SCENE\s+(?P<num>\d+)(?:\s*[:\-–—]\s*(?P<rest>.*))?$", re.IGNORECASE)
_INLINE_DIALOGUE_RE = re.compile(r"^\s*(?P<speaker>[A-Z][A-Za-z0-9\s\.'\-]{1,28}):\s+(?P<line>.+)$")
_ALLCAPS_CUE_RE = re.compile(r"^\s*(?P<speaker>[A-Z][A-Z\s\.'\-]{1,24})(?:\s*\([^)]*\))?\s*$")
_TIME_MARKER_RE = re.compile(
    r"\b(?:DAY\s+\d+|NEXT\s+(?:DAY|MORNING|NIGHT)|(?:ONE|TWO|THREE|FOUR|FIVE|\d+)\s+(?:DAYS?|WEEKS?|MONTHS?|YEARS?|HOURS?)\s+(?:LATER|EARLIER)|"
    r"(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY)|"
    r"(?:JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER)\s+\d{1,2}(?:,?\s+\d{4})?|"
    r"\d{1,2}:\d{2}\s*(?:AM|PM)?|MIDNIGHT|DAWN|DUSK|SUNSET|SUNRISE)\b",
    re.IGNORECASE,
)

# Common prop/object nouns for lightweight heuristic extraction when not given in JSON
_PROP_KEYWORDS = [
    "blue car",
    "red car",
    "black sedan",
    "vintage car",
    "car",
    "brass key",
    "silver key",
    "keycard",
    "master key",
    "key",
    "locked journal",
    "leather journal",
    "journal",
    "diary",
    "notebook",
    "envelope",
    "sealed letter",
    "letter",
    "gold watch",
    "pocket watch",
    "wristwatch",
    "watch",
    "necklace",
    "locket",
    "wedding ring",
    "ring",
    "bracelet",
    "briefcase",
    "suitcase",
    "backpack",
    "satchel",
    "revolver",
    "pistol",
    "knife",
    "usb drive",
    "flash drive",
    "laptop",
    "phone",
    "smartphone",
    "camera",
    "passport",
    "contract",
    "map",
    "painting",
    "violin",
    "glass vial",
    "vial",
    "medicine bottle",
    "umbrella",
    "glasses",
    "coat",
    "blue jacket",
    "red scarf",
    "scarf",
    "ticket",
    "train ticket",
    "photograph",
    "photo",
    "folder",
    "blueprints",
]

_STOP_CHARACTER_CUES = {
    "INT",
    "EXT",
    "CUT TO",
    "FADE IN",
    "FADE OUT",
    "DISSOLVE TO",
    "MATCH CUT",
    "SMASH CUT",
    "END SCENE",
    "CONTINUED",
    "THE END",
    "TITLE CARD",
    "SUPER",
    "FLASHBACK",
    "LATER",
    "SCENE",
    "EPISODE",
    "NOTES",
    "DIALOGUE",
    "ACTION",
    "TRANSITION",
    "DAY",
    "NIGHT",
    "MORNING",
    "EVENING",
    "AFTERNOON",
}


class ScriptProcessingError(ValueError):
    """Raised when an uploaded file fails validation or parsing."""


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_upload(filename: str, data: bytes, max_bytes: int) -> str:
    """Validate uploaded script extension and size; returns lowercase extension."""
    if not filename or "." not in filename:
        raise ScriptProcessingError("Uploaded file must include a valid extension (.json, .txt, .pdf, .docx).")
    ext = Path(filename).suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ScriptProcessingError(
            f"Unsupported file type '.{ext}'. Allowed types: JSON, TXT, PDF, DOCX."
        )
    if not data or len(data.strip()) == 0:
        raise ScriptProcessingError(f"'{filename}' is empty. Please upload a file containing script text.")
    if len(data) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise ScriptProcessingError(f"'{filename}' exceeds the {limit_mb} MB upload limit.")
    return ext


def extract_raw_text(data: bytes, ext: str, filename: str) -> str:
    """Extract plain text from TXT, PDF, or DOCX bytes."""
    if ext == "txt":
        for enc in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                continue
        raise ScriptProcessingError(f"Could not decode text file '{filename}'.")

    if ext == "pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ScriptProcessingError("PDF support requires 'pypdf'. Install requirements.txt.") from exc
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n\n".join(p.strip() for p in pages if p.strip())
            if not text.strip():
                raise ScriptProcessingError(f"No selectable text could be extracted from PDF '{filename}'.")
            return text
        except ScriptProcessingError:
            raise
        except Exception as exc:
            raise ScriptProcessingError(f"Failed to read PDF '{filename}': {exc}") from exc

    if ext == "docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise ScriptProcessingError("DOCX support requires 'python-docx'. Install requirements.txt.") from exc
        try:
            doc = Document(io.BytesIO(data))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            text = "\n".join(paragraphs)
            if not text.strip():
                raise ScriptProcessingError(f"No text found inside DOCX '{filename}'.")
            return text
        except ScriptProcessingError:
            raise
        except Exception as exc:
            raise ScriptProcessingError(f"Failed to read DOCX '{filename}': {exc}") from exc

    raise ScriptProcessingError(f"Unsupported extension '{ext}'.")


def infer_episode_number(filename: str, fallback: int) -> int:
    match = re.search(r"(?:ep|episode|e)[\s_\-]*(\d{1,3})", filename, re.IGNORECASE)
    if match:
        return max(1, int(match.group(1)))
    return fallback


def infer_episode_title(filename: str, episode_number: int, payload_title: str = "") -> str:
    if payload_title and payload_title.strip():
        return payload_title.strip()
    stem = Path(filename).stem
    cleaned = re.sub(r"[_\-]+", " ", stem).strip()
    return cleaned.title() if cleaned else f"Episode {episode_number}"


def process_script_file(
    project_id: str,
    filename: str,
    data: bytes,
    episode_number: Optional[int] = None,
    episode_title: str = "",
    max_bytes: int = 20 * 1024 * 1024,
) -> Tuple[Episode, List[Scene]]:
    """Validate, parse, and chunk a script upload into structured Episode + Scene objects."""
    ext = validate_upload(filename, data, max_bytes)
    content_hash = compute_sha256(data)
    ep_num = episode_number if episode_number and episode_number > 0 else infer_episode_number(filename, 1)
    episode_id = f"ep_{project_id[:8]}_{ep_num:02d}_{content_hash[:8]}"

    if ext == "json":
        title_hint, scenes = _parse_json_script(project_id, episode_id, ep_num, data, filename)
        final_title = infer_episode_title(filename, ep_num, episode_title or title_hint)
        excerpt = scenes[0].raw_text[:320] if scenes else ""
    else:
        raw_text = extract_raw_text(data, ext, filename)
        final_title = infer_episode_title(filename, ep_num, episode_title)
        scenes = _parse_text_script(project_id, episode_id, ep_num, raw_text)
        excerpt = raw_text.strip()[:320]

    if not scenes:
        raise ScriptProcessingError(f"Could not extract any scenes from '{filename}'.")

    all_chars = sorted({c for sc in scenes for c in sc.characters if c})
    all_objs = sorted({o for sc in scenes for o in sc.objects if o})

    episode = Episode(
        id=episode_id,
        project_id=project_id,
        episode_number=ep_num,
        title=final_title,
        filename=filename,
        file_type=ext.upper(),
        file_size_bytes=len(data),
        content_hash=content_hash,
        processing_status="Processed",
        scene_count=len(scenes),
        character_count=len(all_chars),
        object_count=len(all_objs),
        uploaded_at=utc_now_iso(),
        raw_excerpt=excerpt,
    )
    return episode, scenes


def _parse_json_script(
    project_id: str,
    episode_id: str,
    episode_number: int,
    data: bytes,
    filename: str,
) -> Tuple[str, List[Scene]]:
    try:
        payload = json.loads(data.decode("utf-8-sig"))
    except Exception as exc:
        raise ScriptProcessingError(f"Invalid JSON in '{filename}': {exc}") from exc

    title_hint = ""
    raw_scenes: List[Dict] = []

    if isinstance(payload, dict):
        title_hint = str(payload.get("title") or payload.get("episode_title") or "")
        if "episode_number" in payload and isinstance(payload["episode_number"], int):
            episode_number = payload["episode_number"]
        if isinstance(payload.get("scenes"), list):
            raw_scenes = payload["scenes"]
        elif isinstance(payload.get("episodes"), list) and payload["episodes"]:
            # If user uploaded a single-episode wrapper array, use first episode
            first_ep = payload["episodes"][0]
            title_hint = title_hint or str(first_ep.get("title", ""))
            raw_scenes = first_ep.get("scenes", [])
        else:
            raw_scenes = [payload]
    elif isinstance(payload, list):
        raw_scenes = payload
    else:
        raise ScriptProcessingError(f"Unsupported JSON structure in '{filename}'. Expected object with 'scenes' array or list of scenes.")

    scenes: List[Scene] = []
    for idx, item in enumerate(raw_scenes, start=1):
        if not isinstance(item, dict):
            continue
        sc_num = int(item.get("scene_number") or idx)
        sc_code = str(item.get("scene_id") or f"EP{episode_number:02d}-SC{sc_num:02d}")
        location = str(item.get("location") or "Unspecified Location").strip()
        time_of_day = str(item.get("time_of_day") or item.get("time") or "Unspecified").strip()
        timeline_marker = str(item.get("timeline") or item.get("timeline_marker") or "").strip()
        heading = str(item.get("heading") or f"{location} - {time_of_day}").strip()

        dialogue_list: List[SceneDialogueLine] = []
        raw_dialogue = item.get("dialogue", [])
        if isinstance(raw_dialogue, list):
            for d in raw_dialogue:
                if isinstance(d, dict):
                    speaker = str(d.get("character") or d.get("speaker") or "").strip()
                    line = str(d.get("line") or d.get("text") or "").strip()
                    if speaker and line:
                        dialogue_list.append(SceneDialogueLine(character=_normalize_name(speaker), line=line))
                elif isinstance(d, str) and ":" in d:
                    sp, ln = d.split(":", 1)
                    dialogue_list.append(SceneDialogueLine(character=_normalize_name(sp), line=ln.strip()))
        elif isinstance(raw_dialogue, str):
            for ln in raw_dialogue.splitlines():
                if ":" in ln:
                    sp, txt = ln.split(":", 1)
                    dialogue_list.append(SceneDialogueLine(character=_normalize_name(sp), line=txt.strip()))

        raw_events = item.get("events", [])
        if isinstance(raw_events, str):
            events = [e.strip() for e in raw_events.split(";") if e.strip()]
        elif isinstance(raw_events, list):
            events = [str(e).strip() for e in raw_events if str(e).strip()]
        else:
            events = []

        raw_chars = item.get("characters", [])
        characters = sorted(
            {
                _normalize_name(str(c))
                for c in (raw_chars if isinstance(raw_chars, list) else [])
                if str(c).strip()
            }
            | {d.character for d in dialogue_list}
        )

        # Build rich raw_text for embedding & evidence citation
        body_parts = [f"Scene {sc_code} | {heading}"]
        if timeline_marker:
            body_parts.append(f"Timeline: {timeline_marker}")
        if item.get("description") or item.get("summary") or item.get("raw_text") or item.get("action"):
            body_parts.append(
                str(item.get("raw_text") or item.get("action") or item.get("description") or item.get("summary")).strip()
            )
        if events:
            body_parts.append("Events: " + " | ".join(events))
        if dialogue_list:
            body_parts.append("\n".join(f"{d.character}: {d.line}" for d in dialogue_list))
        full_text = "\n".join(body_parts).strip()

        raw_objs = item.get("objects") or item.get("props") or []
        if isinstance(raw_objs, list) and raw_objs:
            objects = sorted({str(o).strip().title() for o in raw_objs if str(o).strip()})
        else:
            objects = _extract_objects_from_text(full_text)

        chunk_hash = compute_sha256(f"{project_id}:{sc_code}:{full_text}".encode("utf-8"))
        scenes.append(
            Scene(
                id=f"sc_{uuid.uuid4().hex[:10]}",
                project_id=project_id,
                episode_id=episode_id,
                episode_number=episode_number,
                scene_id=sc_code,
                scene_number=sc_num,
                heading=heading,
                location=location,
                time_of_day=time_of_day,
                timeline_marker=timeline_marker,
                characters=characters,
                objects=objects,
                events=events if events else _extract_events_from_text(full_text),
                dialogue=dialogue_list,
                raw_text=full_text,
                chunk_hash=chunk_hash,
            )
        )
    return title_hint, scenes


def _parse_text_script(
    project_id: str,
    episode_id: str,
    episode_number: int,
    raw_text: str,
) -> List[Scene]:
    lines = [ln.rstrip() for ln in raw_text.replace("\r\n", "\n").splitlines()]
    blocks: List[Dict] = []
    current: Optional[Dict] = None

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current is not None:
                current["lines"].append("")
            continue

        m_scene = _SCENE_HEADER_RE.match(stripped)
        m_slug = _SLUGLINE_RE.match(stripped)

        if m_scene:
            if current and any(x.strip() for x in current["lines"]):
                blocks.append(current)
            rest = (m_scene.group("rest") or "").strip()
            current = {
                "heading": stripped,
                "location": rest.split("-")[0].strip() if rest else "Unspecified Location",
                "time_of_day": rest.split("-")[-1].strip() if "-" in rest else "Unspecified",
                "lines": [],
            }
            continue

        if m_slug:
            if current and any(x.strip() for x in current["lines"]):
                blocks.append(current)
            loc = m_slug.group("loc").strip()
            tod = (m_slug.group("tod") or "Unspecified").strip()
            current = {
                "heading": stripped,
                "location": f"{m_slug.group('int_ext').upper()} {loc}",
                "time_of_day": tod,
                "lines": [],
            }
            continue

        if current is None:
            current = {
                "heading": f"Episode {episode_number} – Opening",
                "location": "Unspecified Location",
                "time_of_day": "Unspecified",
                "lines": [],
            }
        current["lines"].append(stripped)

    if current and any(x.strip() for x in current["lines"]):
        blocks.append(current)

    # If text had no sluglines/scene headers and is very long, split by paragraph groups
    if len(blocks) == 1 and len(raw_text) > 2200:
        paras = [p.strip() for p in re.split(r"\n\s*\n", raw_text) if p.strip()]
        chunked_blocks = []
        buf: List[str] = []
        buf_len = 0
        for p in paras:
            if buf and buf_len + len(p) > 1200:
                chunked_blocks.append(
                    {
                        "heading": f"Episode {episode_number} – Segment {len(chunked_blocks)+1}",
                        "location": "Unspecified Location",
                        "time_of_day": "Unspecified",
                        "lines": buf,
                    }
                )
                buf, buf_len = [], 0
            buf.append(p)
            buf_len += len(p)
        if buf:
            chunked_blocks.append(
                {
                    "heading": f"Episode {episode_number} – Segment {len(chunked_blocks)+1}",
                    "location": "Unspecified Location",
                    "time_of_day": "Unspecified",
                    "lines": buf,
                }
            )
        blocks = chunked_blocks

    scenes: List[Scene] = []
    for idx, blk in enumerate(blocks, start=1):
        sc_code = f"EP{episode_number:02d}-SC{idx:02d}"
        blk_lines = [ln for ln in blk["lines"] if ln is not None]
        text_body = "\n".join(blk_lines).strip()
        dialogue = _extract_dialogue_from_lines(blk_lines)
        characters = sorted({d.character for d in dialogue} | _extract_inline_names(text_body, {d.character for d in dialogue}))
        objects = _extract_objects_from_text(text_body)
        events = _extract_events_from_text(text_body)
        timeline_marker = _extract_timeline_marker(blk["heading"] + " " + text_body)
        full_text = f"Scene {sc_code} | {blk['heading']}\n{text_body}".strip()
        chunk_hash = compute_sha256(f"{project_id}:{sc_code}:{full_text}".encode("utf-8"))

        scenes.append(
            Scene(
                id=f"sc_{uuid.uuid4().hex[:10]}",
                project_id=project_id,
                episode_id=episode_id,
                episode_number=episode_number,
                scene_id=sc_code,
                scene_number=idx,
                heading=blk["heading"],
                location=blk["location"],
                time_of_day=blk["time_of_day"],
                timeline_marker=timeline_marker,
                characters=characters,
                objects=objects,
                events=events,
                dialogue=dialogue,
                raw_text=full_text,
                chunk_hash=chunk_hash,
            )
        )
    return scenes


def _normalize_name(name: str) -> str:
    cleaned = re.sub(r"\([^)]*\)", "", name).strip(" :-.,\t")
    if cleaned.isupper():
        return cleaned.title()
    return cleaned


def _extract_dialogue_from_lines(lines: List[str]) -> List[SceneDialogueLine]:
    result: List[SceneDialogueLine] = []
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if not ln:
            i += 1
            continue
        m_inline = _INLINE_DIALOGUE_RE.match(ln)
        if m_inline:
            speaker = m_inline.group("speaker").strip()
            if speaker.upper() not in _STOP_CHARACTER_CUES:
                result.append(
                    SceneDialogueLine(character=_normalize_name(speaker), line=m_inline.group("line").strip())
                )
            i += 1
            continue
        m_cue = _ALLCAPS_CUE_RE.match(ln)
        if m_cue and i + 1 < len(lines):
            speaker = m_cue.group("speaker").strip()
            nxt = lines[i + 1].strip()
            if speaker not in _STOP_CHARACTER_CUES and nxt and not _ALLCAPS_CUE_RE.match(nxt) and not _SLUGLINE_RE.match(nxt):
                if nxt.startswith("(") and nxt.endswith(")") and i + 2 < len(lines):
                    nxt = lines[i + 2].strip()
                    i += 1
                result.append(SceneDialogueLine(character=_normalize_name(speaker), line=nxt))
                i += 2
                continue
        i += 1
    return result


def _extract_inline_names(text: str, known: set) -> set:
    found = set()
    # Add character names that already appear as dialogue speakers if mentioned cleanly
    for pat in (
        re.compile(r"\b([A-Z][a-z]{2,16})\s+(?:gives|gave|hands|handed|takes|took|arrives|enters|leaves|walks|drives|opens|closes|tells|asks|finds|sees)\b"),
    ):
        for m in pat.finditer(text):
            nm = m.group(1)
            if nm.upper() not in _STOP_CHARACTER_CUES and nm not in {"The", "She", "His", "Her", "They", "This", "That", "Then", "When", "Later", "After", "Before"}:
                found.add(nm)
    return found | known


def _extract_objects_from_text(text: str) -> List[str]:
    low = text.lower()
    matched: List[str] = []
    for kw in _PROP_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", low):
            # Avoid duplicating generic 'car' if 'blue car' already matched
            if any(kw in existing.lower() and kw != existing.lower() for existing in matched):
                continue
            matched.append(kw.title())
    return sorted(set(matched))[:10]


def _extract_events_from_text(text: str) -> List[str]:
    events: List[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s or _INLINE_DIALOGUE_RE.match(s) or s.startswith(("Scene ", "Timeline:")):
            continue
        if len(s) >= 24 and not s.isupper():
            events.append(s[:180])
        if len(events) >= 4:
            break
    return events


def _extract_timeline_marker(text: str) -> str:
    """Only returns a marker if explicitly stated in the script text."""
    m = _TIME_MARKER_RE.search(text)
    return m.group(0).strip() if m else ""


def scene_to_embedding_text(scene: Scene) -> str:
    """Produce rich canonical text representation for semantic vector indexing."""
    parts = [
        f"Episode {scene.episode_number} | Scene {scene.scene_id}",
        f"Location: {scene.location} | Time of Day: {scene.time_of_day}",
    ]
    if scene.timeline_marker:
        parts.append(f"Timeline Marker: {scene.timeline_marker}")
    if scene.characters:
        parts.append(f"Characters: {', '.join(scene.characters)}")
    if scene.objects:
        parts.append(f"Objects: {', '.join(scene.objects)}")
    if scene.events:
        parts.append("Events: " + " ; ".join(scene.events))
    if scene.dialogue:
        parts.append("Dialogue:\n" + "\n".join(f"{d.character}: {d.line}" for d in scene.dialogue[:12]))
    elif scene.raw_text:
        parts.append(scene.raw_text)
    return "\n".join(parts)
