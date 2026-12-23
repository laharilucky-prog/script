"""Page 8: Timeline Analysis — Chronological Events & Conflict Highlighting."""

from __future__ import annotations

import html
import plotly.graph_objects as go
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_page_banner
from frontend.styles import PALETTE


def render_timeline(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "Timeline Analysis",
        "Inspect chronological order across episodes. Explicit markers only—SceneWise never fabricates missing dates or times.",
        image_file="banner.jpg",
        kicker="Chronology & Sequence Verification",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Found", "Upload scripts to visualize your series timeline.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    chosen_label = st.selectbox("Project", proj_labels, index=default_idx, key="tl_proj_select")
    project = projects[proj_labels.index(chosen_label)]
    st.session_state["active_project_id"] = project.id

    scenes = service.db.list_scenes(project.id)
    if not scenes:
        make_empty_state("No Scenes Indexed", "Upload episodes to populate the chronological timeline.")
        return

    contradictions = service.db.list_contradictions(project.id)
    conflict_scene_ids = set()
    conflict_notes = {}
    for c in contradictions:
        if "timeline" in c.category.lower() or "sequence" in c.description.lower() or "order" in c.title.lower():
            for ref in c.scene_references:
                conflict_scene_ids.add(ref.scene_id)
                conflict_notes[ref.scene_id] = c.title or c.description[:120]

    # Filters
    all_eps = sorted({s.episode_number for s in scenes})
    all_chars = sorted({ch for s in scenes for ch in s.characters})
    all_locs = sorted({s.location for s in scenes})

    f1, f2, f3, f4 = st.columns(4)
    with f1:
        f_ep = st.selectbox("Episode", ["All"] + [f"EP{e:02d}" for e in all_eps])
    with f2:
        f_char = st.selectbox("Character", ["All"] + all_chars)
    with f3:
        f_loc = st.selectbox("Location", ["All"] + all_locs)
    with f4:
        f_cat = st.selectbox("Event Filter", ["All Scenes", "Only Conflicts", "With Explicit Time Marker"])

    filtered = scenes
    if f_ep != "All":
        ep_n = int(f_ep.replace("EP", ""))
        filtered = [s for s in filtered if s.episode_number == ep_n]
    if f_char != "All":
        filtered = [s for s in filtered if f_char in s.characters]
    if f_loc != "All":
        filtered = [s for s in filtered if s.location == f_loc]
    if f_cat == "Only Conflicts":
        filtered = [s for s in filtered if s.scene_id in conflict_scene_ids]
    elif f_cat == "With Explicit Time Marker":
        filtered = [s for s in filtered if bool(s.timeline_marker)]

    if not filtered:
        st.info("No timeline events match these filters.")
        return

    # Horizontal Plotly Visual Timeline
    x_pos = list(range(1, len(filtered) + 1))
    y_vals = [s.episode_number for s in filtered]
    colors = [PALETTE["coral"] if s.scene_id in conflict_scene_ids else PALETTE["teal"] for s in filtered]
    labels = [s.scene_id for s in filtered]
    hovers = [
        f"<b>{s.scene_id}</b><br>Location: {s.location}<br>"
        f"Timeline: {s.timeline_marker or 'Not specified in script'}<br>"
        f"Characters: {', '.join(s.characters) or 'None'}"
        + (f"<br><b style='color:#E6748E'>⚠ {conflict_notes[s.scene_id]}</b>" if s.scene_id in conflict_scene_ids else "")
        for s in filtered
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x_pos,
            y=y_vals,
            mode="lines+markers+text",
            line=dict(color=PALETTE["blue_grey"], width=2.5, dash="dot"),
            marker=dict(size=18, color=colors, line=dict(color=PALETTE["ivory"], width=3)),
            text=labels,
            textposition="top center",
            textfont=dict(size=10.5, color=PALETTE["ink"], family="DM Sans"),
            hovertemplate="%{customdata}<extra></extra>",
            customdata=hovers,
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(250,249,241,0.55)",
        height=310,
        margin=dict(t=32, b=36, l=46, r=24),
        xaxis=dict(title="Script Sequence Order", showgrid=False, tickfont=dict(color=PALETTE["ink_muted"])),
        yaxis=dict(
            title="Episode",
            dtick=1,
            gridcolor="rgba(167,188,189,0.28)",
            tickfont=dict(color=PALETTE["ink_soft"]),
            tickprefix="EP",
        ),
        showlegend=False,
    )
    with st.container(border=True):
        st.markdown("#### Visual Sequence Map")
        st.caption("Teal = Normal progression · Coral Pink = Flagged timeline conflict.")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # Detailed Vertical Editorial Timeline
    st.markdown(f"#### Chronological Scene Events ({len(filtered)})")
    for s in filtered:
        is_conflict = s.scene_id in conflict_scene_ids
        cls = "sw-tl-item conflict" if is_conflict else "sw-tl-item"
        tm = s.timeline_marker if s.timeline_marker else "Time not specified in source script"
        conflict_html = (
            f'<div style="margin-top:0.45rem;color:#9F2C48;font-size:0.84rem;font-weight:600;">⚠ Conflict Alert: {html.escape(conflict_notes[s.scene_id])}</div>'
            if is_conflict
            else ""
        )
        ev_text = s.events[0] if s.events else s.raw_text.replace("\n", " ")[:180]
        chars_html = " ".join(f'<span class="sw-pill sw-pill-lavender">{html.escape(ch)}</span>' for ch in s.characters[:6])

        st.markdown(
            f"""
            <div class="{cls}">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                    <div>
                        <span class="sw-pill {'sw-pill-high' if is_conflict else 'sw-pill-teal'}">{html.escape(s.scene_id)}</span>
                        <span class="sw-pill sw-pill-grey">EP{s.episode_number:02d} · {html.escape(s.location)}</span>
                    </div>
                    <span style="font-size:0.8rem;font-weight:600;color:#4A5F61;">⏱ {html.escape(tm)}</span>
                </div>
                <p style="margin:0.45rem 0 0.4rem;font-size:0.9rem;color:#223335;">{html.escape(ev_text)}</p>
                <div>{chars_html}</div>
                {conflict_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
