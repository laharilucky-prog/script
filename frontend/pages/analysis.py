"""Page 5: AI Consistency Analysis Workspace."""

from __future__ import annotations

import streamlit as st

from backend.models import AnalysisCategory
from backend.rag_service import SceneWiseService
from frontend.components import (
    make_empty_state,
    render_demo_notice,
    render_page_banner,
    review_pill,
    severity_pill,
    status_pill,
)

_EXAMPLE_QUERIES = [
    "Does John use the same car after giving it to David?",
    "Does Mary's character personality or knowledge change between episodes?",
    "Does the timeline of events remain consistent?",
    "Does any character know information before it is revealed?",
    "Are there any contradictions in the storyline?",
]


def render_analysis(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    health = service.get_health()
    render_page_banner(
        "Discover Every Inconsistency.",
        "Run cross-episode RAG analysis powered by LlamaIndex, Qdrant, BAAI/bge-small-en-v1.5, and Gemini 2.5 Flash.",
        image_file="threads.jpg",
        kicker="AI Continuity Engine",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Projects Ready", "Create a project and upload episodes before running consistency analysis.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    chosen_label = st.selectbox("Select Project", proj_labels, index=default_idx, key="an_proj_select")
    project = projects[proj_labels.index(chosen_label)]
    st.session_state["active_project_id"] = project.id

    render_demo_notice(is_demo_key=health.demo_mode_active, is_demo_project=project.is_demo)

    episodes = service.db.list_episodes(project.id)
    if not episodes:
        make_empty_state("No Episodes in This Project", "Upload scripts first so SceneWise can retrieve scenes for analysis.")
        if st.button("Go to Upload Scripts", type="primary"):
            navigate("Upload Scripts")
        return

    ep_options = [e.episode_number for e in episodes]
    ep_fmt = {e.episode_number: f"EP{e.episode_number:02d} — {e.title}" for e in episodes}

    with st.container(border=True):
        c1, c2 = st.columns([1.2, 1], gap="medium")
        with c1:
            selected_eps = st.multiselect(
                "Episodes to Focus On (cross-episode evidence is always retrieved)",
                options=ep_options,
                default=ep_options,
                format_func=lambda n: ep_fmt.get(n, f"EP{n:02d}"),
            )
        with c2:
            category = st.selectbox(
                "Analysis Category",
                options=[cat.value for cat in AnalysisCategory],
                index=5,
            )

        st.markdown("**Optional Natural-Language Query**")
        q_default = st.session_state.pop("prefill_analysis_query", st.session_state.get("an_query_val", ""))
        query = st.text_area(
            "Ask a specific continuity question",
            value=q_default,
            placeholder="e.g., Does John use the same car after giving it to David?",
            height=78,
            label_visibility="collapsed",
        )
        st.session_state["an_query_val"] = query

        st.caption("Try an example query:")
        chip_cols = st.columns(3)
        for i, ex in enumerate(_EXAMPLE_QUERIES):
            with chip_cols[i % 3]:
                if st.button(ex, key=f"an_ex_{i}", use_container_width=True):
                    st.session_state["prefill_analysis_query"] = ex
                    st.rerun()

        st.markdown("<div style='height:0.4rem;'></div>", unsafe_allow_html=True)
        run_btn = st.button("✦ Analyze My Script", type="primary", use_container_width=True, key="an_run_btn")

    if run_btn:
        try:
            with st.status("Running SceneWise RAG consistency pipeline...", expanded=True) as status:
                st.write("📖 Reading uploaded scenes from SQLite...")
                scene_pool = service.db.list_scenes(project.id)
                st.write(f"✓ Loaded **{len(scene_pool)}** scene(s) across project **{project.name}**.")

                st.write("🔎 Retrieving related episodes via Qdrant + exact entity matching...")
                retrieval_q = query.strip() or f"{category} continuity across episodes"
                matched_scenes, citations = service.retriever.retrieve(
                    project_id=project.id,
                    query=retrieval_q,
                    top_k=18,
                    episode_numbers=selected_eps or ep_options,
                    cross_episode_expand=True,
                )
                ep_span = sorted({s.episode_number for s in matched_scenes})
                st.write(f"✓ Retrieved **{len(matched_scenes)}** relevant scene(s) spanning Episode(s) {', '.join(map(str, ep_span))}.")

                st.write("⚖ Comparing narrative events & checking character/object consistency...")
                if health.gemini_configured:
                    st.write(f"✦ Invoking **{health.gemini_model}** with strict Pydantic JSON validation...")
                else:
                    st.write("ℹ No `GEMINI_API_KEY` set — running clearly labelled **Demo Mode** local rule preview...")

                report, items = service.run_analysis(
                    project_id=project.id,
                    category=category,
                    episode_numbers=selected_eps or ep_options,
                    query=query,
                )
                st.write("▤ Saving validated contradiction report...")
                status.update(
                    label=f"Analysis complete — {len(items)} finding(s) ({report.analysis_mode.upper()} mode).",
                    state="complete",
                )

            st.session_state["latest_analysis_report_id"] = report.id
            st.toast(f"Report saved with {len(items)} finding(s)!")

            st.markdown("### Latest Analysis Result")
            with st.container(border=True):
                mode_badge = (
                    '<span class="sw-pill sw-pill-teal">LIVE GEMINI 2.5 FLASH</span>'
                    if report.analysis_mode == "live"
                    else '<span class="sw-pill sw-pill-lavender">DEMO MODE PREVIEW</span>'
                )
                st.markdown(f"{mode_badge} &nbsp; **{report.title}**", unsafe_allow_html=True)
                st.write(report.summary)
                if report.notes:
                    for n in report.notes:
                        st.caption(f"• {n}")

            if not items:
                st.success("No contradictions were flagged in the retrieved scenes for this query.")
            else:
                for it in items:
                    st.markdown(
                        f"""
                        <div class="sw-ct-card">
                            <div>
                                <span style="font-weight:700;color:#4D8E8A;margin-right:8px;">{it.id}</span>
                                {severity_pill(it.severity.value)}
                                {status_pill(it.finding_status.value)}
                                <span class="sw-pill sw-pill-grey">{it.category}</span>
                                {review_pill(it.review_status.value)}
                            </div>
                            <h4 style="font-family:'Playfair Display',serif;margin:0.55rem 0 0.35rem;">{it.title}</h4>
                            <p style="font-size:0.9rem;color:#223335;margin-bottom:0.4rem;">{it.description}</p>
                            <div class="sw-ct-fix"><strong>Suggested Correction:</strong> {it.suggested_correction}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            if st.button("Open Full Contradiction Report →", type="primary"):
                navigate("Contradiction Reports")

        except Exception as exc:
            st.error(f"Analysis failed: {exc}")
            st.caption("Verify your `GEMINI_API_KEY` and network access in Settings, or clear the key to use Demo Mode preview.")
