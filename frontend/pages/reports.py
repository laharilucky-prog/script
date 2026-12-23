"""Page 7: Contradiction Reports with Filters, Review Actions, Scene Viewer, and Multi-Format Export."""

from __future__ import annotations

import html
import streamlit as st

from backend.models import ReviewStatus
from backend.rag_service import SceneWiseService
from backend.report_generator import export_csv, export_html, export_json, export_markdown
from frontend.components import (
    make_empty_state,
    render_demo_notice,
    render_page_banner,
    review_pill,
    severity_pill,
    status_pill,
)


def render_reports(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    health = service.get_health()
    render_page_banner(
        "Contradiction Reports",
        "Inspect scene-cited evidence, separate confirmed contradictions from possible inconsistencies, and export studio reports.",
        image_file="banner.jpg",
        kicker="Continuity Audit & Exports",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Found", "Create a project and run an analysis to generate contradiction reports.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    chosen_label = st.selectbox("Project", proj_labels, index=default_idx, key="rep_proj_select")
    project = projects[proj_labels.index(chosen_label)]
    st.session_state["active_project_id"] = project.id

    render_demo_notice(is_demo_key=health.demo_mode_active, is_demo_project=project.is_demo)

    reports = service.db.list_reports(project.id)
    all_items = service.db.list_contradictions(project.id)
    if not all_items and not reports:
        make_empty_state("No Reports Generated Yet", "Run an AI Consistency Analysis to generate structured contradiction reports.")
        if st.button("Start AI Analysis", type="primary"):
            navigate("AI Consistency Analysis")
        return

    # Optional report selector
    rep_opts = ["All Reports"] + [f"{r.title} ({r.created_at[:10]} · {r.analysis_mode.upper()})" for r in reports]
    rep_sel = st.selectbox("Report Scope", rep_opts, index=0)
    active_report = None if rep_sel == "All Reports" else reports[rep_opts.index(rep_sel) - 1]
    items = service.db.list_contradictions(project.id, active_report.id if active_report else None)

    if active_report:
        with st.container(border=True):
            st.markdown(f"**Summary:** {active_report.summary}")
            st.caption(
                f"Mode: `{active_report.analysis_mode.upper()}` · Model: `{active_report.model_used}` · "
                f"Scenes retrieved: `{active_report.scenes_retrieved}` · Embeddings: `{active_report.embedding_model}`"
            )

    # Filters
    f1, f2, f3, f4 = st.columns(4)
    categories = sorted({c.category for c in items})
    episodes = sorted({e for c in items for e in c.episode_numbers})
    with f1:
        f_cat = st.selectbox("Category", ["All"] + categories)
    with f2:
        f_sev = st.selectbox("Severity", ["All", "High", "Medium", "Low"])
    with f3:
        f_ep = st.selectbox("Episode", ["All"] + [f"EP{e:02d}" for e in episodes])
    with f4:
        f_rev = st.selectbox("Review Status", ["All"] + [s.value for s in ReviewStatus])

    filtered = items
    if f_cat != "All":
        filtered = [c for c in filtered if c.category == f_cat]
    if f_sev != "All":
        filtered = [c for c in filtered if c.severity.value == f_sev]
    if f_ep != "All":
        ep_n = int(f_ep.replace("EP", ""))
        filtered = [c for c in filtered if ep_n in c.episode_numbers]
    if f_rev != "All":
        filtered = [c for c in filtered if c.review_status.value == f_rev]

    # Export Toolbar
    st.markdown("#### Export Report")
    e1, e2, e3, e4 = st.columns(4)
    slug = project.name.lower().replace(" ", "_")[:24]
    with e1:
        st.download_button(
            "↓ Export JSON",
            data=export_json(project, filtered, active_report),
            file_name=f"scenewise_{slug}_report.json",
            mime="application/json",
            use_container_width=True,
        )
    with e2:
        st.download_button(
            "↓ Export CSV",
            data=export_csv(filtered),
            file_name=f"scenewise_{slug}_report.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with e3:
        st.download_button(
            "↓ Export Markdown",
            data=export_markdown(project, filtered, active_report),
            file_name=f"scenewise_{slug}_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with e4:
        st.download_button(
            "↓ Printable HTML",
            data=export_html(project, filtered, active_report),
            file_name=f"scenewise_{slug}_report.html",
            mime="text/html",
            use_container_width=True,
        )

    st.markdown(f"#### Showing {len(filtered)} Finding(s)")
    if not filtered:
        st.info("No contradictions match the current filter combination.")
        return

    for c in filtered:
        demo_tag = '<span class="sw-pill sw-pill-lavender">DEMO</span>' if c.is_demo else ""
        refs_label = ", ".join(f"EP{r.episode_number:02d} · {r.scene_id}" for r in c.scene_references) or "N/A"
        conf_html = ""
        if c.confidence_score is not None:
            conf_html = (
                f'<span class="sw-pill sw-pill-teal" title="{html.escape(c.confidence_basis or "")}">'
                f'Retrieval Score: {c.confidence_score:.2f}</span>'
            )

        ev_html = "".join(f"<li style='margin-bottom:3px;'>{html.escape(e)}</li>" for e in c.evidence) or "<li>No direct quotes recorded.</li>"

        st.markdown(
            f"""
            <div class="sw-ct-card">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                    <div>
                        <span style="font-weight:700;color:#4D8E8A;font-size:0.86rem;margin-right:8px;">{html.escape(c.id)}</span>
                        {severity_pill(c.severity.value)}
                        {status_pill(c.finding_status.value)}
                        <span class="sw-pill sw-pill-grey">{html.escape(c.category)}</span>
                        {demo_tag}
                        {conf_html}
                    </div>
                    {review_pill(c.review_status.value)}
                </div>
                <h3 style="margin:0.55rem 0 0.25rem;font-size:1.22rem;">{html.escape(c.title or c.category)}</h3>
                <div style="font-size:0.82rem;color:#526769;margin-bottom:0.5rem;"><strong>Scenes:</strong> {html.escape(refs_label)}</div>
                <p style="font-size:0.91rem;margin:0 0 0.45rem;">{html.escape(c.description)}</p>
                <div class="sw-ct-evidence"><strong>Script Evidence:</strong><ul style="margin:0.35rem 0 0;padding-left:1.2rem;">{ev_html}</ul></div>
                <div class="sw-ct-fix"><strong>Suggested Correction:</strong> {html.escape(c.suggested_correction)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Interactive actions row
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            if st.button("Mark Reviewed", key=f"rp_rev_{c.id}", use_container_width=True):
                service.db.update_contradiction_status(c.id, project.id, ReviewStatus.REVIEWED)
                st.toast(f"{c.id} marked as Reviewed.")
                st.rerun()
        with a2:
            if st.button("Accept Suggestion", key=f"rp_acc_{c.id}", type="primary", use_container_width=True):
                service.db.update_contradiction_status(c.id, project.id, ReviewStatus.ACCEPTED)
                st.toast(f"Accepted suggestion for {c.id}.")
                st.rerun()
        with a3:
            if st.button("Dismiss", key=f"rp_dis_{c.id}", use_container_width=True):
                service.db.update_contradiction_status(c.id, project.id, ReviewStatus.DISMISSED)
                st.toast(f"{c.id} dismissed.")
                st.rerun()
        with a4:
            if st.button("View Related Scenes", key=f"rp_sc_{c.id}", use_container_width=True):
                st.session_state[f"show_scenes_{c.id}"] = not st.session_state.get(f"show_scenes_{c.id}", False)

        with st.expander(f"Expand AI Explanation & Metadata — {c.id}", expanded=False):
            st.markdown(f"**Explanation:** {c.explanation}")
            if c.entities_involved:
                st.markdown("**Entities Involved:** " + ", ".join(f"`{e}`" for e in c.entities_involved))
            if c.confidence_basis:
                st.caption(f"Score methodology: {c.confidence_basis}")
            elif c.confidence_score is None:
                st.caption("Confidence score omitted because no calibrated scoring signal applies to this finding.")

        if st.session_state.get(f"show_scenes_{c.id}"):
            with st.container(border=True):
                st.markdown("##### Related Source Scenes")
                for ref in c.scene_references:
                    full_sc = service.db.get_scene_by_code(project.id, ref.scene_id)
                    if full_sc:
                        st.markdown(f"**EP{full_sc.episode_number:02d} · {full_sc.scene_id}** — *{full_sc.location}* ({full_sc.time_of_day})")
                        st.caption(full_sc.raw_text)
                    else:
                        st.markdown(f"**EP{ref.episode_number:02d} · {ref.scene_id}** — {ref.excerpt}")
