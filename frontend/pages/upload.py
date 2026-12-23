"""Page 3: Script Upload & Knowledge Base Indexing."""

from __future__ import annotations

import html
from pathlib import Path
import streamlit as st

from backend.config import SAMPLE_SCRIPTS_DIR
from backend.data_processor import ScriptProcessingError, infer_episode_number
from backend.rag_service import SceneWiseService
from backend.sample_data import write_sample_script_files
from frontend.components import render_page_banner


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def render_upload(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "Bring Your Story to Life.",
        "Upload multiple JSON, TXT, PDF, or DOCX episodes to extract scenes and build your isolated RAG knowledge base.",
        image_file="studio.jpg",
        kicker="Script Ingestion Pipeline",
    )

    projects = service.db.list_projects()
    mode_col1, mode_col2 = st.columns([1.2, 1], gap="medium")

    with mode_col1:
        st.markdown("#### 1. Choose or Create Project")
        project_mode = st.radio(
            "Target project",
            ["Select Existing Project", "Create New Project"],
            horizontal=True,
            label_visibility="collapsed",
        )
        target_project_id = None

        if project_mode == "Create New Project" or not projects:
            with st.container(border=True):
                new_name = st.text_input("Project Name *", placeholder="e.g., Echoes of Autumn", key="up_new_proj_name")
                new_series = st.text_input("Series Title", placeholder="e.g., Echoes of Autumn — Season 1", key="up_new_series")
                new_genre = st.selectbox("Genre", ["Drama", "Mystery Drama", "Sci-Fi", "Thriller", "Comedy", "Crime", "Fantasy"], key="up_new_genre")
                if st.button("Create & Select Project", key="up_create_proj_btn", type="primary"):
                    if not new_name.strip():
                        st.error("Please enter a project name.")
                    else:
                        proj = service.db.create_project(name=new_name, series_title=new_series, genre=new_genre)
                        st.session_state["active_project_id"] = proj.id
                        st.toast(f"Created '{proj.name}'!")
                        st.rerun()
            target_project_id = active_project_id if project_mode != "Create New Project" else None
        else:
            labels = [p.name for p in projects]
            idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
            chosen_label = st.selectbox("Project", labels, index=idx, key="up_proj_select")
            chosen_proj = projects[labels.index(chosen_label)]
            target_project_id = chosen_proj.id
            st.session_state["active_project_id"] = target_project_id
            st.caption(f"Series: **{chosen_proj.series_title or chosen_proj.name}** · Existing episodes: **{len(service.db.list_episodes(chosen_proj.id))}**")

    with mode_col2:
        st.markdown("#### Quick Sample Scripts")
        with st.container(border=True):
            st.caption("Need test files to verify JSON or TXT script ingestion? Download a ready-made sample script below.")
            sample_paths = write_sample_script_files()
            for sp in [p for p in sample_paths if p.suffix in {".txt", ".json"}][:3]:
                st.download_button(
                    label=f"↓ {sp.name}",
                    data=sp.read_bytes(),
                    file_name=sp.name,
                    mime="application/json" if sp.suffix == ".json" else "text/plain",
                    use_container_width=True,
                    key=f"dl_sample_{sp.name}",
                )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    st.markdown("#### 2. Upload Episode Scripts")

    uploaded_files = st.file_uploader(
        "Drag & drop episode scripts (JSON, TXT, PDF, DOCX)",
        type=["json", "txt", "pdf", "docx"],
        accept_multiple_files=True,
        key="script_multi_uploader",
    )

    ep_overrides = {}
    if uploaded_files:
        st.markdown("##### Ready to Process")
        existing_eps = service.db.list_episodes(target_project_id) if target_project_id else []
        next_ep = (max((e.episode_number for e in existing_eps), default=0)) + 1

        for i, f in enumerate(uploaded_files):
            ext = Path(f.name).suffix.lstrip(".").upper()
            inferred = infer_episode_number(f.name, next_ep + i)
            with st.container(border=True):
                r1, r2, r3, r4 = st.columns([2.2, 0.8, 0.9, 1.3])
                with r1:
                    st.markdown(f"**{html.escape(f.name)}**")
                    st.caption(f"Type: `{ext}` · Size: `{_format_size(f.size)}` · Status: Ready")
                with r2:
                    ep_num = st.number_input("Episode #", min_value=1, max_value=999, value=int(inferred), key=f"up_epnum_{i}_{f.name}")
                with r3:
                    st.markdown(f"<div style='padding-top:1.7rem;'><span class='sw-pill sw-pill-teal'>{ext}</span></div>", unsafe_allow_html=True)
                with r4:
                    ep_title = st.text_input("Episode Title (optional)", value="", placeholder=f"Episode {ep_num}", key=f"up_eptitle_{i}_{f.name}")
                ep_overrides[f.name] = (int(ep_num), ep_title)

        process_btn = st.button(
            "Process & Build Knowledge Base",
            type="primary",
            disabled=not bool(target_project_id),
            use_container_width=True,
            key="up_process_btn",
        )

        if not target_project_id:
            st.info("Create or select a project above before processing scripts.")

        if process_btn and target_project_id:
            total_scenes = 0
            total_chars = set()
            total_objs = set()
            processed_count = 0
            results = []

            with st.status("Building SceneWise knowledge base...", expanded=True) as status:
                for f in uploaded_files:
                    ep_num, ep_title = ep_overrides[f.name]
                    st.write(f"Parsing **{f.name}** (Episode {ep_num})...")
                    try:
                        raw_bytes = f.getvalue()
                        ep, info = service.ingest_script(
                            project_id=target_project_id,
                            filename=f.name,
                            data=raw_bytes,
                            episode_number=ep_num,
                            episode_title=ep_title,
                        )
                        if info["status"] == "duplicate":
                            st.warning(info["message"])
                        else:
                            processed_count += 1
                            total_scenes += info["scenes"]
                            if ep:
                                ep_scenes = service.db.list_scenes(target_project_id, episode_id=ep.id)
                                for sc in ep_scenes:
                                    total_chars.update(sc.characters)
                                    total_objs.update(sc.objects)
                            st.write(f"✓ Extracted **{info['scenes']}** scene(s) · {info['message']}")
                        results.append((f.name, info))
                    except ScriptProcessingError as exc:
                        st.error(f"✗ {exc}")
                        results.append((f.name, {"status": "error", "message": str(exc)}))
                    except Exception as exc:
                        st.error(f"✗ Unexpected error processing '{f.name}': {exc}")
                        results.append((f.name, {"status": "error", "message": str(exc)}))

                status.update(
                    label=f"Finished — {processed_count} new episode(s) processed.",
                    state="complete" if processed_count > 0 or not any(r[1]["status"] == "error" for r in results) else "error",
                )

            st.session_state["last_upload_summary"] = {
                "episodes": processed_count,
                "scenes": total_scenes,
                "characters": len(total_chars),
                "objects": len(total_objs),
                "results": results,
            }

    if "last_upload_summary" in st.session_state:
        s = st.session_state["last_upload_summary"]
        st.markdown("#### Processing Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Episodes Processed", s["episodes"])
        m2.metric("Scenes Extracted", s["scenes"])
        m3.metric("Characters Identified", s["characters"])
        m4.metric("Objects Identified", s["objects"])

        a1, a2, _ = st.columns([1.2, 1.2, 2])
        with a1:
            if st.button("Open Script Library →", key="up_go_lib", use_container_width=True):
                navigate("Script Library")
        with a2:
            if st.button("Run AI Analysis →", key="up_go_ai", type="primary", use_container_width=True):
                navigate("AI Consistency Analysis")
