"""My Projects management page (CRUD + strict project isolation switching)."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_page_banner


def render_projects(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "My Projects",
        "Keep every television series strictly isolated so scripts never mix across analyses.",
        image_file="studio.jpg",
        kicker="Project Workspace",
    )

    with st.expander("＋ Create New Series Project", expanded=not bool(service.db.list_projects())):
        with st.form("create_project_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                p_name = st.text_input("Project Name *", placeholder="e.g., Harborline Season 1")
                p_genre = st.selectbox("Genre", ["Drama", "Mystery Drama", "Sci-Fi", "Thriller", "Comedy", "Crime", "Fantasy", "Other"])
            with c2:
                p_series = st.text_input("Series Title", placeholder="e.g., Harborline")
                p_desc = st.text_area("Logline / Notes", placeholder="Brief description of the show or season...", height=82)
            submitted = st.form_submit_button("Create Project", type="primary")
            if submitted:
                if not p_name.strip():
                    st.error("Please provide a project name.")
                else:
                    proj = service.db.create_project(name=p_name, series_title=p_series, description=p_desc, genre=p_genre)
                    st.session_state["active_project_id"] = proj.id
                    st.toast(f"Project '{proj.name}' created!")
                    st.rerun()

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Created", "Create a project above to organize your episodes and continuity reports.")
        return

    st.markdown(f"#### {len(projects)} Workspace Project(s)")
    for p in projects:
        pstats = service.db.get_project_stats(p.id)
        vec_count = service.vector_store.count_project_points(p.id)
        is_active = p.id == active_project_id
        badge = '<span class="sw-pill sw-pill-lavender">DEMO SAMPLE</span>' if p.is_demo else '<span class="sw-pill sw-pill-teal">ACTIVE</span>'
        active_tag = '<span class="sw-pill sw-pill-teal">● Selected</span>' if is_active else ""

        st.markdown(
            f"""
            <div class="sw-card" style="border-color:{'#6BB1AD' if is_active else '#CFD8D5'};">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;">
                    <div>
                        <h3 style="margin:0 0 0.25rem;">{html.escape(p.name)}</h3>
                        <div style="font-size:0.84rem;color:#526769;margin-bottom:0.45rem;">
                            Series: <strong>{html.escape(p.series_title or p.name)}</strong> · Genre: {html.escape(p.genre)} · Updated {html.escape(p.updated_at[:10])}
                        </div>
                        <p style="font-size:0.89rem;color:#4A5F61;margin:0 0 0.5rem;">{html.escape(p.description or 'No description added.')}</p>
                        <div>
                            <span class="sw-pill sw-pill-grey">{pstats['episodes']} Episodes</span>
                            <span class="sw-pill sw-pill-grey">{pstats['scenes']} Scenes</span>
                            <span class="sw-pill sw-pill-grey">{vec_count} Qdrant Vectors</span>
                            <span class="sw-pill sw-pill-coral-soft">{pstats['contradictions']} Findings</span>
                        </div>
                    </div>
                    <div>{badge}{active_tag}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        b1, b2, b3, b4 = st.columns([1.2, 1.2, 1.2, 1.2])
        with b1:
            if st.button("Select Workspace" if not is_active else "Selected ✓", key=f"pr_sel_{p.id}", disabled=is_active, type="primary", use_container_width=True):
                st.session_state["active_project_id"] = p.id
                st.toast(f"Switched to {p.name}")
                st.rerun()
        with b2:
            if st.button("Upload Scripts", key=f"pr_up_{p.id}", use_container_width=True):
                st.session_state["active_project_id"] = p.id
                navigate("Upload Scripts")
        with b3:
            if st.button("Analyze Continuity", key=f"pr_ai_{p.id}", use_container_width=True):
                st.session_state["active_project_id"] = p.id
                navigate("AI Consistency Analysis")
        with b4:
            if st.button("Delete Project", key=f"pr_del_{p.id}", use_container_width=True):
                st.session_state[f"confirm_del_proj_{p.id}"] = True

        if st.session_state.get(f"confirm_del_proj_{p.id}"):
            st.warning(f"Delete **{p.name}** and all of its episodes, scenes, vectors, and reports? This cannot be undone.")
            cc1, cc2, _ = st.columns([1, 1, 2])
            with cc1:
                if st.button("Confirm Delete", key=f"pr_cdel_{p.id}", type="primary"):
                    service.delete_project(p.id)
                    remaining = service.db.list_projects()
                    st.session_state["active_project_id"] = remaining[0].id if remaining else None
                    st.session_state.pop(f"confirm_del_proj_{p.id}", None)
                    st.toast("Project deleted.")
                    st.rerun()
            with cc2:
                if st.button("Cancel", key=f"pr_ccancel_{p.id}"):
                    st.session_state.pop(f"confirm_del_proj_{p.id}", None)
                    st.rerun()
