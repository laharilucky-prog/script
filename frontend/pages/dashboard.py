"""Page 2: Dashboard / Overview Control Room."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from backend.report_generator import compute_report_breakdown
from frontend.components import (
    make_category_donut,
    make_empty_state,
    make_severity_bar,
    render_demo_notice,
    render_kpi_card,
    render_page_banner,
)
from frontend.styles import PALETTE


def render_dashboard(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    user = service.db.get_user()
    project = service.db.get_project(active_project_id) if active_project_id else None
    health = service.get_health()

    subtitle = (
        f"Your creative control room for narrative consistency · Active project: {project.name}"
        if project
        else "Your creative control room for narrative consistency."
    )
    render_page_banner("Welcome to SceneWise", subtitle, image_file="banner.jpg", kicker=f"Studio · {user.get('name', 'Workspace')}")
    render_demo_notice(is_demo_key=health.demo_mode_active, is_demo_project=bool(project and project.is_demo))

    # Quick Actions Bar
    qa1, qa2, qa3, qa4 = st.columns(4, gap="small")
    with qa1:
        if st.button("＋ Upload New Script", type="primary", use_container_width=True, key="dash_qa_up"):
            navigate("Upload Scripts")
    with qa2:
        if st.button("✦ Start AI Analysis", use_container_width=True, key="dash_qa_ai"):
            navigate("AI Consistency Analysis")
    with qa3:
        if st.button("▤ View Reports", use_container_width=True, key="dash_qa_rep"):
            navigate("Contradiction Reports")
    with qa4:
        if st.button("💬 Ask AI", use_container_width=True, key="dash_qa_ask"):
            navigate("Ask AI")

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # 4 KPI Cards (scoped to active project if selected, else workspace totals)
    stats = service.db.get_project_stats(project.id if project else None)
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        render_kpi_card("Total Episodes", stats["episodes"], "Processed & stored", PALETTE["teal"])
    with k2:
        render_kpi_card("Total Scenes", stats["scenes"], "Indexed for retrieval", PALETTE["periwinkle"])
    with k3:
        render_kpi_card("Contradictions Detected", stats["contradictions"], "Across reports", PALETTE["soft_pink"])
    with k4:
        render_kpi_card("High-Severity Issues", stats["high_severity"], "Require immediate review", PALETTE["coral"])

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # Charts Row: Contradiction Overview Donut + Severity Distribution Bar
    contradictions = service.db.list_contradictions(project.id if project else None)
    breakdown = compute_report_breakdown(contradictions)

    c_left, c_right = st.columns([1.05, 0.95], gap="medium")
    with c_left:
        with st.container(border=True):
            st.markdown("#### Contradiction Overview")
            st.caption("Distribution across character, object, timeline, dialogue, and storyline dimensions.")
            st.plotly_chart(make_category_donut(breakdown["categories"]), use_container_width=True, config={"displayModeBar": False})
    with c_right:
        with st.container(border=True):
            st.markdown("#### Severity Distribution")
            st.caption("Coral Pink = High · Soft Pink = Medium · Periwinkle Blue = Low.")
            st.plotly_chart(make_severity_bar(breakdown["severities"]), use_container_width=True, config={"displayModeBar": False})
            rs = breakdown["review_states"]
            st.markdown(
                f"""
                <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.2rem;">
                    <span class="sw-pill sw-pill-grey">Pending: {rs.get('Pending', 0)}</span>
                    <span class="sw-pill sw-pill-teal">Reviewed: {rs.get('Reviewed', 0)}</span>
                    <span class="sw-pill sw-pill-lavender">Accepted: {rs.get('Accepted Suggestion', 0)}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    # Bottom Row: Recent Projects & Recent Activity
    b_left, b_right = st.columns([1.25, 0.85], gap="medium")
    with b_left:
        st.markdown("#### Recent Projects")
        projects = service.db.list_projects()
        if not projects:
            make_empty_state("No Projects Yet", "Create your first project in Upload Scripts to begin analyzing episodes.")
        else:
            for p in projects[:5]:
                pstats = service.db.get_project_stats(p.id)
                is_active = bool(project and p.id == project.id)
                badge_cls = "sw-pill-lavender" if p.is_demo else "sw-pill-teal"
                border_col = PALETTE["teal"] if is_active else PALETTE["border"]
                st.markdown(
                    f"""
                    <div class="sw-card" style="padding:1rem 1.2rem;border-color:{border_col};margin-bottom:0.65rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
                            <div>
                                <div style="font-family:'Playfair Display',serif;font-weight:600;font-size:1.05rem;color:#223335;">
                                    {html.escape(p.name)}
                                </div>
                                <div style="font-size:0.8rem;color:#526769;margin-top:2px;">
                                    {pstats['episodes']} episode(s) · {pstats['scenes']} scene(s) · {pstats['contradictions']} finding(s) · Updated {html.escape(p.updated_at[:10])}
                                </div>
                            </div>
                            <span class="sw-pill {badge_cls}">{html.escape(p.status)}</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                act_c1, act_c2 = st.columns([1, 3])
                with act_c1:
                    if st.button("Open Project" if not is_active else "Active ✓", key=f"dash_open_{p.id}", disabled=is_active, use_container_width=True):
                        st.session_state["active_project_id"] = p.id
                        st.rerun()

    with b_right:
        st.markdown("#### Recent Activity")
        events = service.db.list_activity(project.id if project else None, limit=7)
        if not events:
            st.info("Activity from uploads, analyses, and reviews will appear here.")
        else:
            icon_map = {"upload": "📄", "analysis": "✦", "report": "▤", "review": "✓", "project": "🎬"}
            for ev in events:
                ico = icon_map.get(ev.event_type, "•")
                st.markdown(
                    f"""
                    <div style="background:#FAF9F1;border:1px solid #D6DDD9;border-radius:14px;padding:0.7rem 0.9rem;margin-bottom:0.5rem;">
                        <div style="font-size:0.86rem;font-weight:600;color:#223335;">{ico} {html.escape(ev.title)}</div>
                        <div style="font-size:0.76rem;color:#5A6E70;margin-top:2px;">{html.escape(ev.detail)} · {html.escape(ev.created_at[:16].replace('T',' '))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
