"""Page 10: Object Continuity Tracker."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_page_banner


def render_objects(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "Object Tracker",
        "Follow key props across episodes, trace ownership transfers, and spot unexplained reappearances.",
        image_file="reel.jpg",
        kicker="Prop & Ownership Continuity",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Found", "Upload scripts to track recurring props and ownership changes.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    chosen_label = st.selectbox("Project", proj_labels, index=default_idx, key="obj_proj_select")
    project = projects[proj_labels.index(chosen_label)]
    st.session_state["active_project_id"] = project.id

    objects = service.db.build_object_profiles(project.id)
    if not objects:
        make_empty_state("No Recurring Objects Detected", "Include an 'objects' list in JSON uploads or prop mentions in screenplay text.")
        return

    f1, f2 = st.columns([2, 1])
    with f1:
        q = st.text_input("Search Objects", placeholder="e.g., Blue Car, Brass Key, Gold Watch...")
    with f2:
        only_flagged = st.checkbox("Show only flagged continuity risks", value=False)

    shown = objects
    if q.strip():
        shown = [o for o in shown if q.strip().lower() in o.name.lower()]
    if only_flagged:
        shown = [o for o in shown if o.has_potential_conflict]

    st.markdown(f"#### Tracked Objects ({len(shown)})")
    for o in shown:
        border_col = "#E6748E" if o.has_potential_conflict else "#CFD8D5"
        status_badge = (
            '<span class="sw-pill sw-pill-high">CONTINUITY ALERT</span>'
            if o.has_potential_conflict
            else '<span class="sw-pill sw-pill-teal">TRACKED</span>'
        )
        eps = ", ".join(f"EP{e:02d}" for e in o.episodes)
        scenes_str = " → ".join(o.scene_ids)
        conflict_html = (
            f'<div class="sw-ct-evidence" style="background:#FCE8ED;border-color:#E5A9A9;color:#7A233A;">'
            f'<strong>Flagged Issue:</strong> {html.escape(o.conflict_note)}</div>'
            if o.has_potential_conflict
            else ""
        )

        st.markdown(
            f"""
            <div class="sw-card" style="border-color:{border_col};">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <h3 style="margin:0;font-size:1.25rem;">{html.escape(o.name)}</h3>
                    {status_badge}
                </div>
                <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:0.6rem;margin:0.75rem 0;">
                    <div style="background:#F4F3E7;padding:0.55rem 0.75rem;border-radius:10px;font-size:0.82rem;">
                        <span style="color:#677B7D;">First Appearance</span><br/><strong>{html.escape(o.first_appearance)}</strong>
                    </div>
                    <div style="background:#F4F3E7;padding:0.55rem 0.75rem;border-radius:10px;font-size:0.82rem;">
                        <span style="color:#677B7D;">Last Appearance</span><br/><strong>{html.escape(o.last_appearance)}</strong>
                    </div>
                    <div style="background:#E2F0EE;padding:0.55rem 0.75rem;border-radius:10px;font-size:0.82rem;">
                        <span style="color:#3A6A66;">Current Owner</span><br/><strong>{html.escape(o.current_owner)}</strong>
                    </div>
                    <div style="background:#F2ECF9;padding:0.55rem 0.75rem;border-radius:10px;font-size:0.82rem;">
                        <span style="color:#4E3A73;">Previous Owner</span><br/><strong>{html.escape(o.previous_owner)}</strong>
                    </div>
                </div>
                <div style="font-size:0.84rem;color:#4A5F61;">
                    <strong>Episodes:</strong> {html.escape(eps)} &nbsp;|&nbsp; <strong>Scene Trail:</strong> {html.escape(scenes_str)}
                </div>
                {conflict_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if o.ownership_changes:
            with st.expander(f"Ownership Transfer Log — {o.name} ({len(o.ownership_changes)})"):
                for oc in o.ownership_changes:
                    st.markdown(
                        f"- **EP{oc.episode_number:02d} · {oc.scene_id}**: `{oc.from_owner}` → `{oc.to_owner}` (*\"{oc.excerpt}\"*)"
                    )

        if st.button(f"Analyze '{o.name}' Continuity with AI", key=f"obj_an_{o.name}"):
            st.session_state["prefill_analysis_query"] = f"Check the ownership and continuity of the {o.name} across all episodes."
            navigate("AI Consistency Analysis")
