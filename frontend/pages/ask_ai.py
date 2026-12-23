"""Page 6: Ask AI Conversational RAG Assistant."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_demo_notice, render_page_banner

_SUGGESTIONS = [
    "Summarize John's character development.",
    "Find all scenes involving the blue car.",
    "What are the major events in Episode 3?",
    "Are there inconsistencies between Episodes 1 and 4?",
    "Which characters know about the secret?",
    "Explain the timeline of the story.",
]


def render_ask_ai(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    health = service.get_health()
    render_page_banner(
        "Ask Your Story Anything.",
        "Converse directly with your uploaded scripts through SceneWise's multi-episode RAG knowledge base.",
        image_file="threads.jpg",
        kicker="Conversational RAG Assistant",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Scripts Available", "Upload at least one script before chatting with Ask AI.")
        return

    proj_labels = [p.name for p in projects]
    default_idx = next((i for i, p in enumerate(projects) if p.id == active_project_id), 0)
    top_l, top_r = st.columns([3, 1])
    with top_l:
        chosen_label = st.selectbox("Active Script Knowledge Base", proj_labels, index=default_idx, key="ask_proj_select")
        project = projects[proj_labels.index(chosen_label)]
        st.session_state["active_project_id"] = project.id
    with top_r:
        st.markdown("<div style='height:1.7rem;'></div>", unsafe_allow_html=True)
        if st.button("Clear Conversation", use_container_width=True, key="ask_clear_btn"):
            service.db.clear_chat_messages(project.id)
            st.toast("Conversation cleared.")
            st.rerun()

    render_demo_notice(is_demo_key=health.demo_mode_active, is_demo_project=project.is_demo)

    # Suggested prompt chips
    st.caption("Suggested questions:")
    chip_cols = st.columns(3)
    queued_prompt = None
    for i, prompt in enumerate(_SUGGESTIONS):
        with chip_cols[i % 3]:
            if st.button(prompt, key=f"ask_chip_{i}", use_container_width=True):
                queued_prompt = prompt

    # Render chat history
    history = service.db.list_chat_messages(project.id)
    if not history:
        make_empty_state(
            "Start a Conversation With Your Story",
            "Ask about character arcs, prop ownership, timelines, dialogue promises, or cross-episode plot threads.",
            image_file="reel.jpg",
        )
    else:
        for msg in history:
            with st.chat_message("user" if msg.role == "user" else "assistant"):
                if msg.role == "assistant":
                    badge = (
                        '<span class="sw-pill sw-pill-teal">RAG + Gemini</span>'
                        if msg.mode == "live"
                        else '<span class="sw-pill sw-pill-lavender">RAG Retrieval Preview (Demo Mode)</span>'
                    )
                    st.markdown(badge, unsafe_allow_html=True)
                st.markdown(msg.content)
                if msg.citations:
                    with st.expander(f"📎 View {len(msg.citations)} Cited Scene(s)"):
                        for c in msg.citations:
                            score_txt = f" · Score: {c.score:.2f}" if c.score is not None else ""
                            st.markdown(
                                f"""<div style="background:#F4F3E7;border-radius:10px;padding:0.55rem 0.85rem;margin-bottom:0.4rem;font-size:0.84rem;">
                                    <strong style="color:#4D8E8A;">EP{c.episode_number:02d} · {html.escape(c.scene_id)}</strong>
                                    <span style="color:#677B7D;"> · {html.escape(c.location)} · {html.escape(c.match_type)}{score_txt}</span><br/>
                                    <span style="color:#223335;">{html.escape(c.excerpt)}</span>
                                </div>""",
                                unsafe_allow_html=True,
                            )

    typed_prompt = st.chat_input("Ask a question about your uploaded scripts...")
    active_prompt = queued_prompt or typed_prompt
    if active_prompt:
        with st.spinner("Retrieving relevant scenes across episodes..."):
            try:
                service.ask_story(project.id, active_prompt)
            except Exception as exc:
                st.error(f"Could not generate answer: {exc}")
        st.rerun()
