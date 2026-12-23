"""Clearly labelled Demo Sample dataset ('The Glass Meridian', 4 episodes).

Seeded ONLY as a clearly marked Demo Sample project so reviewers can explore
every page immediately even before uploading their own scripts or configuring a
Gemini API key. Also exports downloadable .json & .txt sample files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from backend.config import SAMPLE_SCRIPTS_DIR
from backend.data_processor import process_script_file
from backend.database import Database
from backend.models import (
    AnalysisReport,
    ContradictionItem,
    FindingStatus,
    ReviewStatus,
    SceneReference,
    Severity,
    utc_now_iso,
)
from backend.vector_store import VectorStoreManager

DEMO_PROJECT_ID = "proj_demo_glass_meridian"

DEMO_EPISODES_DATA: List[Dict] = [
    {
        "episode_number": 1,
        "title": "The Brass Key",
        "filename": "EP01_The_Brass_Key.json",
        "scenes": [
            {
                "scene_id": "EP01-SC01",
                "scene_number": 1,
                "location": "INT. HARBOR CAFE",
                "time_of_day": "MORNING",
                "timeline": "Day 1 - 08:30 AM",
                "characters": ["John", "Maya"],
                "objects": ["Blue Car", "Brass Key", "Leather Journal"],
                "events": [
                    "John parks his blue car outside the cafe and arrives carrying the leather journal.",
                    "John promises Maya he will never tell David about the harbor warehouse.",
                ],
                "dialogue": [
                    {"character": "John", "line": "I drove the blue car straight from the station. Nobody followed me."},
                    {"character": "Maya", "line": "Promise me you will keep the brass key hidden and never tell David about the warehouse."},
                    {"character": "John", "line": "You have my word. David knows nothing about it."},
                ],
                "raw_text": (
                    "John parks his blue car outside Harbor Cafe at 8:30 AM on Day 1. "
                    "He carries a weathered leather journal and a brass key. "
                    "John insists he is strictly loyal and promises Maya he will keep the harbor warehouse secret from David."
                ),
            },
            {
                "scene_id": "EP01-SC02",
                "scene_number": 2,
                "location": "EXT. HARBOR PROMENADE",
                "time_of_day": "AFTERNOON",
                "timeline": "Day 1 - 02:15 PM",
                "characters": ["David", "Mary"],
                "objects": ["Gold Watch", "Sealed Letter"],
                "events": [
                    "Mary warns David she has never visited the Westbridge archive in her life.",
                    "David checks his broken gold watch stopped at 2:00 PM.",
                ],
                "dialogue": [
                    {"character": "Mary", "line": "I've never set foot inside the Westbridge archive. I wouldn't even know where the entrance is."},
                    {"character": "David", "line": "Funny—my gold watch stopped dead at two o'clock, right before you arrived."},
                ],
                "raw_text": (
                    "Mary walks briskly along the Harbor Promenade with David. She states firmly that she has never visited "
                    "the Westbridge archive. David pulls out a sealed letter and checks his gold watch, which has stopped at 2:00 PM."
                ),
            },
            {
                "scene_id": "EP01-SC03",
                "scene_number": 3,
                "location": "INT. MAYA'S STUDIO",
                "time_of_day": "EVENING",
                "timeline": "Day 1 - 07:45 PM",
                "characters": ["Maya", "John"],
                "objects": ["Brass Key", "Blue Car"],
                "events": [
                    "John hides the brass key behind a framed blueprint.",
                    "Maya reveals she is allergic to lavender tea.",
                ],
                "dialogue": [
                    {"character": "Maya", "line": "Put the brass key behind the blueprint frame. And please, no lavender tea—I'm severely allergic."},
                    {"character": "John", "line": "Got it. I left the blue car locked downstairs."},
                ],
                "raw_text": (
                    "Rain taps the tall studio windows. John hides the brass key behind a framed blueprint. "
                    "Maya warns John that she is severely allergic to lavender tea."
                ),
            },
        ],
    },
    {
        "episode_number": 2,
        "title": "Transfer of Trust",
        "filename": "EP02_Transfer_Of_Trust.json",
        "scenes": [
            {
                "scene_id": "EP02-SC01",
                "scene_number": 1,
                "location": "EXT. RIVERFRONT GARAGE",
                "time_of_day": "MORNING",
                "timeline": "Day 2 - 09:00 AM",
                "characters": ["John", "David"],
                "objects": ["Blue Car", "Brass Key"],
                "events": [
                    "John gives his blue car to David permanently so David can leave town quickly.",
                    "David accepts the registration papers and drives away in the blue car.",
                ],
                "dialogue": [
                    {"character": "John", "line": "Take the blue car, David. It's yours now—signed title and both sets of keys."},
                    {"character": "David", "line": "You're sure about this? You won't need it this week?"},
                    {"character": "John", "line": "I'm taking the commuter train from now on. Keep it safe."},
                ],
                "raw_text": (
                    "At the Riverfront Garage on Day 2 morning, John gives his blue car to David permanently, "
                    "handing over the signed title and both keys. David drives away heading east."
                ),
            },
            {
                "scene_id": "EP02-SC02",
                "scene_number": 2,
                "location": "INT. WESTBRIDGE ARCHIVE",
                "time_of_day": "AFTERNOON",
                "timeline": "Day 2 - 03:30 PM",
                "characters": ["Mary", "Elena"],
                "objects": ["Leather Journal", "Flash Drive"],
                "events": [
                    "Elena greets Mary as a regular visitor who knows the archive's back staircase.",
                    "Mary retrieves a hidden flash drive from behind shelf B4.",
                ],
                "dialogue": [
                    {"character": "Elena", "line": "Shelf B4 again, Mary? You always know the fastest way down that back staircase."},
                    {"character": "Mary", "line": "Old habits. Nobody remembers that ledger better than I do."},
                ],
                "raw_text": (
                    "Inside the dim Westbridge archive, Elena greets Mary warmly. Mary walks straight down the hidden "
                    "back staircase to shelf B4 and pulls out a flash drive, recalling the archive layout effortlessly."
                ),
            },
            {
                "scene_id": "EP02-SC03",
                "scene_number": 3,
                "location": "INT. CITY LIBRARY",
                "time_of_day": "EVENING",
                "timeline": "Day 2 - 06:00 PM",
                "characters": ["Maya", "Elena"],
                "objects": ["Sealed Letter", "Brass Key"],
                "events": [
                    "Maya sits calmly sipping a steaming mug of lavender tea while reading the sealed letter.",
                ],
                "dialogue": [
                    {"character": "Elena", "line": "What are you drinking?"},
                    {"character": "Maya", "line": "Fresh lavender tea. My favorite way to unwind before a stakeout."},
                ],
                "raw_text": (
                    "Under brass lamps at the City Library, Maya sips freshly brewed lavender tea while breaking the wax "
                    "seal on the letter Elena brought."
                ),
            },
        ],
    },
    {
        "episode_number": 3,
        "title": "Echoes at Dawn",
        "filename": "EP03_Echoes_At_Dawn.json",
        "scenes": [
            {
                "scene_id": "EP03-SC01",
                "scene_number": 1,
                "location": "EXT. HARBOR WAREHOUSE",
                "time_of_day": "MORNING",
                "timeline": "Day 3 - 07:15 AM",
                "characters": ["John", "Maya"],
                "objects": ["Blue Car", "Flash Drive"],
                "events": [
                    "John arrives at the harbor warehouse driving his blue car with no explanation of how he regained it.",
                ],
                "dialogue": [
                    {"character": "Maya", "line": "You got here fast."},
                    {"character": "John", "line": "I parked my blue car around the corner. Let's check the warehouse before dawn lifts."},
                ],
                "raw_text": (
                    "Early mist covers the dock. John arrives at the harbor warehouse using a blue car and parks "
                    "near the iron gate. No mention is made of David or how John regained possession of the vehicle."
                ),
            },
            {
                "scene_id": "EP03-SC02",
                "scene_number": 2,
                "location": "INT. COMMUTER TRAIN",
                "time_of_day": "NIGHT",
                "timeline": "Day 2 - 09:00 PM",
                "characters": ["David", "Elena"],
                "objects": ["Gold Watch", "Sealed Letter"],
                "events": [
                    "David boards the night train carrying the sealed letter, even though Maya opened it earlier at 6:00 PM.",
                    "David tells Elena he already knows all about the harbor warehouse.",
                ],
                "dialogue": [
                    {"character": "David", "line": "The harbor warehouse is empty—John told me about it last week."},
                    {"character": "Elena", "line": "Wait, your gold watch is ticking again? And how did you get the warehouse address?"},
                ],
                "raw_text": (
                    "On Day 2 at 9:00 PM (out of sequence after Day 3 morning), David checks his working gold watch "
                    "and reveals to Elena that he knows about the harbor warehouse despite John claiming David knew nothing."
                ),
            },
        ],
    },
    {
        "episode_number": 4,
        "title": "The Glass Meridian",
        "filename": "EP04_The_Glass_Meridian.json",
        "scenes": [
            {
                "scene_id": "EP04-SC01",
                "scene_number": 1,
                "location": "INT. HARBOR CAFE",
                "time_of_day": "SUNSET",
                "timeline": "Day 4 - 06:40 PM",
                "characters": ["John", "Maya", "David", "Mary"],
                "objects": ["Brass Key", "Leather Journal", "Flash Drive"],
                "events": [
                    "All four characters confront one another at Harbor Cafe over the harbor warehouse records.",
                    "John admits he kept copies of the leather journal.",
                ],
                "dialogue": [
                    {"character": "Maya", "line": "Wait—if Mary has been to the Westbridge archive before, why did she swear she hadn't?"},
                    {"character": "Mary", "line": "I needed time to make sure the flash drive stayed hidden."},
                    {"character": "John", "line": "It's over. Let's open the brass key locker together."},
                ],
                "raw_text": (
                    "At sunset on Day 4, John, Maya, David, and Mary reconvene at Harbor Cafe. "
                    "They place the brass key, leather journal, and flash drive on the table to decide what happens next."
                ),
            },
            {
                "scene_id": "EP04-SC02",
                "scene_number": 2,
                "location": "EXT. LIGHTHOUSE CLIFF",
                "time_of_day": "DUSK",
                "timeline": "Day 4 - 07:30 PM",
                "characters": ["Elena", "David"],
                "objects": ["Gold Watch", "Sealed Letter"],
                "events": [
                    "Elena watches the lighthouse beam sweep across the bay.",
                    "David keeps the sealed letter safe inside his coat.",
                ],
                "dialogue": [
                    {"character": "Elena", "line": "Do you think the timeline holds once the archive opens tomorrow?"},
                    {"character": "David", "line": "Only if we tell the truth about what happened on Day 2."},
                ],
                "raw_text": (
                    "Cool twilight wraps the cliffside. Elena and David reflect on the events of Day 2 and prepare "
                    "to publish the contents of the sealed letter."
                ),
            },
        ],
    },
]


def write_sample_script_files() -> List[Path]:
    """Write downloadable sample JSON & TXT scripts into data/sample_scripts/."""
    written: List[Path] = []
    SAMPLE_SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    for ep in DEMO_EPISODES_DATA:
        p = SAMPLE_SCRIPTS_DIR / ep["filename"]
        if not p.exists():
            p.write_text(json.dumps(ep, indent=2), encoding="utf-8")
        written.append(p)

    # Also write one screenplay TXT sample so users can test TXT parsing immediately
    txt_path = SAMPLE_SCRIPTS_DIR / "EP05_Bonus_Harbor_Aftermath.txt"
    if not txt_path.exists():
        txt_path.write_text(
            """INT. HARBOR CAFE - MORNING
DAY 5 - 09:10 AM
John sits near the window beside the leather journal. Outside, the blue car is parked across the street.

JOHN
I thought David took the blue car out of town last week.

MAYA
He did. Unless he came back before sunrise and left the brass key on the counter.

EXT. HARBOR PROMENADE - AFTERNOON
Mary watches Elena walk toward the Westbridge archive carrying the sealed letter.
""",
            encoding="utf-8",
        )
    written.append(txt_path)
    return written


def seed_demo_project(db: Database, vector_store: VectorStoreManager) -> bool:
    """Seed the clearly labelled Demo Sample project if it does not yet exist."""
    write_sample_script_files()
    if db.get_project(DEMO_PROJECT_ID) is not None:
        return False

    proj = db.create_project(
        name="The Glass Meridian (Demo Sample)",
        series_title="The Glass Meridian — Season 1",
        description=(
            "Clearly labelled sample mystery series (4 episodes, 10 scenes) included so you can "
            "explore SceneWise's continuity workspace, charts, trackers, and RAG views immediately."
        ),
        genre="Mystery Drama",
        is_demo=True,
        project_id=DEMO_PROJECT_ID,
    )

    all_scenes = []
    for ep_data in DEMO_EPISODES_DATA:
        raw = json.dumps(ep_data).encode("utf-8")
        ep, scenes = process_script_file(
            project_id=proj.id,
            filename=ep_data["filename"],
            data=raw,
            episode_number=ep_data["episode_number"],
            episode_title=ep_data["title"],
        )
        db.save_episode_and_scenes(ep, scenes)
        all_scenes.extend(scenes)

    if all_scenes:
        vector_store.index_scenes(all_scenes)

    report_id = "rpt_demo_sample_01"
    demo_contradictions = [
        ContradictionItem(
            id="DEMO-001",
            report_id=report_id,
            project_id=proj.id,
            category="Object Continuity Errors",
            severity=Severity.HIGH,
            finding_status=FindingStatus.CONFIRMED,
            title="Blue Car Reappears With John After Permanent Transfer to David",
            episode_numbers=[2, 3],
            scene_references=[
                SceneReference(
                    episode_number=2,
                    scene_id="EP02-SC01",
                    location="EXT. RIVERFRONT GARAGE",
                    excerpt="John gives his blue car to David permanently, handing over the signed title and both keys.",
                ),
                SceneReference(
                    episode_number=3,
                    scene_id="EP03-SC01",
                    location="EXT. HARBOR WAREHOUSE",
                    excerpt="John arrives at the harbor warehouse using a blue car and parks near the iron gate.",
                ),
            ],
            description=(
                "John transfers permanent ownership and both sets of keys for his blue car to David in Episode 2. "
                "In Episode 3, John arrives at the warehouse driving a blue car with no explanation of how he regained it."
            ),
            explanation=(
                "Because the transfer in EP02-SC01 explicitly includes the signed title and both keys while David drives "
                "away east, John's unremarked use of the same blue car in EP03-SC01 breaks object continuity."
            ),
            evidence=[
                "EP02-SC01: \"Take the blue car, David. It's yours now—signed title and both sets of keys.\"",
                "EP03-SC01: \"I parked my blue car around the corner. Let's check the warehouse before dawn lifts.\"",
            ],
            suggested_correction=(
                "Add a brief scene or line explaining how John retrieved the blue car from David, or switch John's "
                "Episode 3 arrival to the commuter train he promised to take."
            ),
            entities_involved=["John", "David", "Blue Car"],
            confidence_score=None,
            confidence_basis=None,
            review_status=ReviewStatus.PENDING,
            is_demo=True,
            created_at=utc_now_iso(),
        ),
        ContradictionItem(
            id="DEMO-002",
            report_id=report_id,
            project_id=proj.id,
            category="Character Contradictions",
            severity=Severity.HIGH,
            finding_status=FindingStatus.CONFIRMED,
            title="Mary Claims She Never Visited Westbridge Archive, Then Navigates It Effortlessly",
            episode_numbers=[1, 2],
            scene_references=[
                SceneReference(
                    episode_number=1,
                    scene_id="EP01-SC02",
                    location="EXT. HARBOR PROMENADE",
                    excerpt="I've never set foot inside the Westbridge archive. I wouldn't even know where the entrance is.",
                ),
                SceneReference(
                    episode_number=2,
                    scene_id="EP02-SC02",
                    location="INT. WESTBRIDGE ARCHIVE",
                    excerpt="Elena: 'Shelf B4 again, Mary? You always know the fastest way down that back staircase.'",
                ),
            ],
            description=(
                "In Episode 1, Mary denies ever entering the Westbridge archive. In Episode 2, she is greeted as a "
                "frequent visitor and navigates directly to a hidden shelf."
            ),
            explanation=(
                "Unless Mary was intentionally lying to David in EP01-SC02, this directly contradicts her familiarity "
                "with the archive. Note that Episode 4 partially acknowledges secrecy, so review whether to foreshadow "
                "the deception earlier."
            ),
            evidence=[
                "EP01-SC02: \"I've never set foot inside the Westbridge archive.\"",
                "EP02-SC02: \"Shelf B4 again, Mary? You always know the fastest way down that back staircase.\"",
            ],
            suggested_correction=(
                "Add a subtle beat or visual tell in EP01-SC02 confirming Mary is bluffing David, so viewers perceive "
                "it as intentional character deception rather than a script error."
            ),
            entities_involved=["Mary", "David", "Elena", "Westbridge Archive"],
            confidence_score=None,
            confidence_basis=None,
            review_status=ReviewStatus.PENDING,
            is_demo=True,
            created_at=utc_now_iso(),
        ),
        ContradictionItem(
            id="DEMO-003",
            report_id=report_id,
            project_id=proj.id,
            category="Dialogue Inconsistencies",
            severity=Severity.MEDIUM,
            finding_status=FindingStatus.CONFIRMED,
            title="Maya Drinks Lavender Tea After Declaring Severe Allergy",
            episode_numbers=[1, 2],
            scene_references=[
                SceneReference(
                    episode_number=1,
                    scene_id="EP01-SC03",
                    location="INT. MAYA'S STUDIO",
                    excerpt="And please, no lavender tea—I'm severely allergic.",
                ),
                SceneReference(
                    episode_number=2,
                    scene_id="EP02-SC03",
                    location="INT. CITY LIBRARY",
                    excerpt="Fresh lavender tea. My favorite way to unwind before a stakeout.",
                ),
            ],
            description=(
                "Maya tells John in Episode 1 that she is severely allergic to lavender tea, yet calmly drinks it as "
                "her favorite beverage in Episode 2."
            ),
            explanation="Both lines are stated unconditionally as personal traits one day apart.",
            evidence=[
                "EP01-SC03: \"And please, no lavender tea—I'm severely allergic.\"",
                "EP02-SC03: \"Fresh lavender tea. My favorite way to unwind before a stakeout.\"",
            ],
            suggested_correction="Change the Episode 2 beverage to chamomile or peppermint tea, or remove the allergy line in Episode 1.",
            entities_involved=["Maya"],
            confidence_score=None,
            confidence_basis=None,
            review_status=ReviewStatus.PENDING,
            is_demo=True,
            created_at=utc_now_iso(),
        ),
        ContradictionItem(
            id="DEMO-004",
            report_id=report_id,
            project_id=proj.id,
            category="Timeline Conflicts",
            severity=Severity.HIGH,
            finding_status=FindingStatus.POSSIBLE,
            title="Out-of-Sequence Day 2 Night Scene Appears After Day 3 Morning",
            episode_numbers=[2, 3],
            scene_references=[
                SceneReference(
                    episode_number=3,
                    scene_id="EP03-SC01",
                    location="EXT. HARBOR WAREHOUSE",
                    excerpt="Day 3 - 07:15 AM: Early mist covers the dock.",
                ),
                SceneReference(
                    episode_number=3,
                    scene_id="EP03-SC02",
                    location="INT. COMMUTER TRAIN",
                    excerpt="Day 2 - 09:00 PM: On Day 2 at 9:00 PM (out of sequence after Day 3 morning)...",
                ),
            ],
            description=(
                "EP03-SC02 is tagged 'Day 2 - 09:00 PM' immediately after EP03-SC01 ('Day 3 - 07:15 AM'), without a "
                "flashback slugline or title card."
            ),
            explanation=(
                "Classified as Possible Inconsistency because it may be an intentional non-linear cut, but the scene "
                "lacks an explicit flashback marker and references the sealed letter already opened on Day 2 evening."
            ),
            evidence=[
                "EP03-SC01: \"Timeline: Day 3 - 07:15 AM\"",
                "EP03-SC02: \"Timeline: Day 2 - 09:00 PM\"",
            ],
            suggested_correction=(
                "Add a clear 'FLASHBACK — DAY 2, 9:00 PM' super card if intentional, or move EP03-SC02 before EP03-SC01 "
                "and adjust the sealed letter reference."
            ),
            entities_involved=["David", "Elena", "Sealed Letter"],
            confidence_score=None,
            confidence_basis=None,
            review_status=ReviewStatus.PENDING,
            is_demo=True,
            created_at=utc_now_iso(),
        ),
        ContradictionItem(
            id="DEMO-005",
            report_id=report_id,
            project_id=proj.id,
            category="Storyline Contradictions",
            severity=Severity.MEDIUM,
            finding_status=FindingStatus.POSSIBLE,
            title="David Claims Prior Knowledge of Harbor Warehouse Despite Secrecy Pact",
            episode_numbers=[1, 3],
            scene_references=[
                SceneReference(
                    episode_number=1,
                    scene_id="EP01-SC01",
                    location="INT. HARBOR CAFE",
                    excerpt="John: 'You have my word. David knows nothing about it.'",
                ),
                SceneReference(
                    episode_number=3,
                    scene_id="EP03-SC02",
                    location="INT. COMMUTER TRAIN",
                    excerpt="David: 'The harbor warehouse is empty—John told me about it last week.'",
                ),
            ],
            description=(
                "John promises Maya in Episode 1 that David knows nothing about the harbor warehouse, yet David tells "
                "Elena that John told him about it last week."
            ),
            explanation=(
                "This may indicate either an intentional betrayal/lie by John to Maya or an accidental knowledge-state "
                "contradiction."
            ),
            evidence=[
                "EP01-SC01: \"You have my word. David knows nothing about it.\"",
                "EP03-SC02: \"The harbor warehouse is empty—John told me about it last week.\"",
            ],
            suggested_correction=(
                "Decide whether John is withholding the truth from Maya. If intentional, add a reaction beat in Episode 4 "
                "addressing the betrayal; otherwise revise David's source of information."
            ),
            entities_involved=["John", "David", "Maya"],
            confidence_score=None,
            confidence_basis=None,
            review_status=ReviewStatus.PENDING,
            is_demo=True,
            created_at=utc_now_iso(),
        ),
    ]

    report = AnalysisReport(
        id=report_id,
        project_id=proj.id,
        title="Sample Audit — The Glass Meridian (Demo)",
        category="Complete Narrative Analysis",
        query="Check character, object, timeline, dialogue, and storyline continuity across Episodes 1–4.",
        episode_numbers=[1, 2, 3, 4],
        summary=(
            "DEMO SAMPLE DATA: Pre-seeded reference report illustrating how SceneWise formats confirmed "
            "contradictions vs. possible inconsistencies with scene-level citations. Run a live analysis with "
            "your GEMINI_API_KEY to generate fresh AI findings."
        ),
        analysis_mode="demo",
        model_used="demo-sample-fixture",
        embedding_model=vector_store.embeddings.model_name,
        scenes_retrieved=len(all_scenes),
        total_contradictions=len(demo_contradictions),
        high_severity_count=sum(1 for c in demo_contradictions if c.severity == Severity.HIGH),
        notes=["Demo sample fixture — clearly separated from live Gemini AI analyses."],
        created_at=utc_now_iso(),
    )
    db.save_report(report, demo_contradictions)
    db.log_activity(proj.id, "upload", "Loaded Demo Sample Series", "The Glass Meridian (4 episodes, 10 scenes)")
    db.log_activity(proj.id, "report", "Sample Demo Report Ready", "5 labelled demo findings")
    return True
