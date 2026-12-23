"""Page 9: Character Tracker with Relationship Network Graph & Profile Viewer."""

from __future__ import annotations

import html
import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_page_banner
from frontend.styles import PALETTE


def _make_relationship_graph(profiles) -> go.Figure:
    G = nx.Graph()
    for p in profiles:
        G.add_node(p.name, size=p.total_appearances)
    for p in profiles:
        for other, weight in p.relationships.items():
            if other in G.nodes and not G.has_edge(p.name, other):
                G.add_edge(p.name, other, weight=weight)

    pos = nx.spring_layout(G, seed=42, k=0.9) if len(G.nodes) > 1 else {n: (0.0, 0.0) for n in G.nodes}

    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    node_x, node_y, node_text, node_sizes, node_colors = [], [], [], [], []
    color_cycle = [PALETTE["teal"], PALETTE["lavender"], PALETTE["periwinkle"], PALETTE["soft_pink"], PALETTE["coral"], PALETTE["blue_grey"]]
    for i, p in enumerate(profiles):
        x, y = pos[p.name]
        node_x.append(x)
        node_y.append(y)
        node_text.append(f"{p.name} ({p.total_appearances} scenes)")
        node_sizes.append(24 + min(26, p.total_appearances * 4))
        node_colors.append(color_cycle[i % len(color_cycle)])

    fig = go.Figure()
    if edge_x:
        fig.add_trace(
            go.Scatter(
                x=edge_x,
                y=edge_y,
                mode="lines",
                line=dict(width=1.8, color="rgba(167,188,189,0.75)"),
                hoverinfo="none",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=[p.name for p in profiles],
            textposition="bottom center",
            hovertext=node_text,
            hoverinfo="text",
            marker=dict(size=node_sizes, color=node_colors, line=dict(color=PALETTE["ivory"], width=3)),
            textfont=dict(size=12, color=PALETTE["ink"], family="DM Sans"),
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(250,249,241,0.5)",
        height=310,
        margin=dict(t=14, b=14, l=14, r=14),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        showlegend=False,
    )
    return fig


def render_characters(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "Character Tracker",
        "Monitor character appearances, shared-scene relationships, knowledge cues, and cross-episode consistency.",
        image_file="threads.jpg",
        kicker="Cast & Arc Intelligence",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Found", "Upload scripts to automatically detect and track characters.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    chosen_label = st.selectbox("Project", proj_labels, index=default_idx, key="ch_proj_select")
    project = projects[proj_labels.index(chosen_label)]
    st.session_state["active_project_id"] = project.id

    profiles = service.db.build_character_profiles(project.id)
    if not profiles:
        make_empty_state("No Characters Detected", "Upload scripts containing character cues or JSON character arrays.")
        return

    # Relationship Network Graph
    with st.container(border=True):
        st.markdown("#### Character Relationship Network")
        st.caption("Edges connect characters who share scenes; node size reflects total appearances.")
        st.plotly_chart(_make_relationship_graph(profiles), use_container_width=True, config={"displayModeBar": False})

    # Character Cards Grid
    st.markdown(f"#### Detected Characters ({len(profiles)})")
    selected_name = st.session_state.get("selected_character_name")

    for row_start in range(0, len(profiles), 3):
        cols = st.columns(3, gap="medium")
        for idx, col in enumerate(cols):
            if row_start + idx >= len(profiles):
                break
            ch = profiles[row_start + idx]
            ep_str = ", ".join(f"EP{e:02d}" for e in ch.episodes)
            rel_str = ", ".join(list(ch.relationships.keys())[:3]) or "Solo appearances"
            with col:
                st.markdown(
                    f"""
                    <div class="sw-card" style="padding:1.1rem 1.2rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <h3 style="margin:0;font-size:1.22rem;">{html.escape(ch.name)}</h3>
                            <span class="sw-pill sw-pill-lavender">{ch.total_appearances} scenes</span>
                        </div>
                        <div style="font-size:0.8rem;color:#526769;margin:0.35rem 0;">
                            First: <strong>{html.escape(ch.first_appearance)}</strong> · {html.escape(ep_str)}
                        </div>
                        <div style="font-size:0.81rem;color:#4A5F61;">Shares scenes with: {html.escape(rel_str)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("View Profile", key=f"ch_prof_{ch.name}", use_container_width=True):
                        st.session_state["selected_character_name"] = ch.name
                        selected_name = ch.name
                with b2:
                    if st.button("Check Arc", key=f"ch_chk_{ch.name}", type="primary", use_container_width=True):
                        st.session_state["prefill_analysis_query"] = (
                            f"Does {ch.name} behave consistently across all episodes, including personality, promises, and knowledge?"
                        )
                        navigate("AI Consistency Analysis")

    # Detailed Profile Viewer
    if selected_name:
        target = next((p for p in profiles if p.name == selected_name), None)
        if target:
            st.markdown("---")
            st.markdown(f"### Character Profile — {target.name}")
            p1, p2 = st.columns([1.2, 1], gap="medium")
            with p1:
                with st.container(border=True):
                    st.markdown(f"**Summary:** {target.description}")
                    st.markdown(f"**First Appearance:** `{target.first_appearance}`")
                    st.markdown("**Appearance Timeline:** " + " → ".join(f"`{sid}`" for sid in target.scene_ids))
                    if target.important_events:
                        st.markdown("**Important Events:**")
                        for ev in target.important_events:
                            st.markdown(f"- {ev}")
                    if target.known_facts:
                        st.markdown("**Knowledge & Statement Cues:**")
                        for kf in target.known_facts:
                            st.markdown(f"- {kf}")
            with p2:
                with st.container(border=True):
                    st.markdown("**Relationships (Shared Scenes)**")
                    if target.relationships:
                        for other, cnt in target.relationships.items():
                            st.markdown(f"- **{other}** — {cnt} shared scene(s)")
                    else:
                        st.caption("No co-appearing characters recorded.")
                    if target.dialogue_samples:
                        st.markdown("**Dialogue History Samples**")
                        for ds in target.dialogue_samples[:4]:
                            st.caption(f"[{ds['scene_id']}] \"{ds['line']}\"")
            if st.button(f"Ask AI: Does {target.name} behave consistently across all episodes?", type="primary"):
                st.session_state["prefill_analysis_query"] = f"Does {target.name} behave consistently across all episodes?"
                navigate("AI Consistency Analysis")
