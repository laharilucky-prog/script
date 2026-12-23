"""SCENEWISE – AI Script Continuity Analyzer.

Main Streamlit application entrypoint and multi-page router.
Run with: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from backend.config import load_config
from backend.rag_service import SceneWiseService
from frontend.components import render_brand_logo
from frontend.pages.about import render_about
from frontend.pages.analysis import render_analysis
from frontend.pages.ask_ai import render_ask_ai
from frontend.pages.characters import render_characters
from frontend.pages.dashboard import render_dashboard
from frontend.pages.landing import render_landing
from frontend.pages.library import render_library
from frontend.pages.objects import render_objects
from frontend.pages.projects import render_projects
from frontend.pages.reports import render_reports
from frontend.pages.settings import render_settings
from frontend.pages.timeline import render_timeline
from frontend.pages.upload import render_upload
from frontend.styles import inject_theme

st.set_page_config(
    page_title="SCENEWISE – AI Script Continuity Analyzer",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_ITEMS = [
    ("Landing", "Home"),
    ("Dashboard", "Overview"),
    ("Upload Scripts", "Upload Scripts"),
    ("My Projects", "My Projects"),
    ("Script Library", "Script Library"),
    ("AI Consistency Analysis", "AI Analysis"),
    ("Ask AI", "Ask AI"),
    ("Contradiction Reports", "Reports"),
    ("Timeline Analysis", "Timeline"),
    ("Character Tracker", "Character Tracker"),
    ("Object Tracker", "Object Tracker"),
    ("About the Project", "About Project"),
    ("Settings", "Settings"),
]

NAV_KEYS = [k for k, _ in NAV_ITEMS]
NAV_LABELS = {k: v for k, v in NAV_ITEMS}


@st.cache_resource(show_spinner=False)
def _build_shared_service() -> SceneWiseService:
    """Initialize shared backend persistence & vector services once per process."""
    cfg = load_config()
    svc = SceneWiseService(cfg)
    svc.ensure_demo_seed()
    return svc


def _get_service() -> SceneWiseService:
    """Return a service handle scoped to the current session's optional Gemini API key."""
    base_svc = _build_shared_service()
    raw_override = (st.session_state.get("session_gemini_key") or "").strip()
    if not raw_override:
        return base_svc
    # Build a lightweight per-session wrapper sharing DB, embeddings, and Qdrant without caching the key globally
    session_cfg = load_config(gemini_key_override=raw_override)
    from backend.contradiction_detector import ContradictionDetector

    session_svc = SceneWiseService.__new__(SceneWiseService)
    session_svc.config = session_cfg
    session_svc.db = base_svc.db
    session_svc.embeddings = base_svc.embeddings
    session_svc.vector_store = base_svc.vector_store
    session_svc.retriever = base_svc.retriever
    session_svc.detector = ContradictionDetector(session_cfg)
    return session_svc


def navigate(page_key: str) -> None:
    if page_key in NAV_KEYS:
        st.session_state["pending_page"] = page_key
        st.rerun()


def _on_sidebar_nav_change() -> None:
    st.session_state["current_page"] = st.session_state["sidebar_nav_radio"]


def main() -> None:
    inject_theme()
    service = _get_service()

    if "current_page" not in st.session_state:
        st.session_state["current_page"] = "Landing"
    # Apply any programmatic navigation BEFORE instantiating the sidebar radio widget
    if "pending_page" in st.session_state:
        target_pg = st.session_state.pop("pending_page")
        if target_pg in NAV_KEYS:
            st.session_state["current_page"] = target_pg
            st.session_state["sidebar_nav_radio"] = target_pg
    elif "sidebar_nav_radio" not in st.session_state:
        st.session_state["sidebar_nav_radio"] = st.session_state["current_page"]
    elif st.session_state["sidebar_nav_radio"] != st.session_state["current_page"]:
        st.session_state["sidebar_nav_radio"] = st.session_state["current_page"]

    projects = service.db.list_projects()
    if projects and not st.session_state.get("active_project_id"):
        st.session_state["active_project_id"] = projects[0].id
    elif st.session_state.get("active_project_id"):
        if not service.db.get_project(st.session_state["active_project_id"]):
            st.session_state["active_project_id"] = projects[0].id if projects else None

    active_pid = st.session_state.get("active_project_id")
    current_page = st.session_state["current_page"]

    # Sidebar Navigation
    with st.sidebar:
        render_brand_logo()

        # Quick project selector inside sidebar
        if projects:
            proj_names = [p.name for p in projects]
            p_idx = next((i for i, p in enumerate(projects) if p.id == active_pid), 0)
            chosen_sidebar_proj = st.selectbox(
                "ACTIVE PROJECT",
                proj_names,
                index=p_idx,
                key="sidebar_project_switcher",
            )
            new_pid = projects[proj_names.index(chosen_sidebar_proj)].id
            if new_pid != active_pid:
                st.session_state["active_project_id"] = new_pid
                st.rerun()

        st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

        st.radio(
            "Navigation",
            options=NAV_KEYS,
            format_func=lambda k: NAV_LABELS[k],
            key="sidebar_nav_radio",
            on_change=_on_sidebar_nav_change,
        )

        st.markdown("---")
        mode_dot = "🟢" if service.config.has_gemini_key else "🟣"
        mode_txt = "Gemini 2.5 Flash Live" if service.config.has_gemini_key else "Demo Mode (No API Key)"
        q_txt = service.vector_store.mode.title()
        st.markdown(
            f"""
            <div style="font-size:0.78rem;color:#4A5F61;line-height:1.6;padding:0.2rem 0.2rem;">
                <div>{mode_dot} <strong>{mode_txt}</strong></div>
                <div>◈ Vector DB: <strong>Qdrant ({q_txt})</strong></div>
                <div>✦ Model: <code>{service.config.embedding_model.split('/')[-1]}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Route to selected page
    if current_page == "Landing":
        render_landing(service, navigate)
    elif current_page == "Dashboard":
        render_dashboard(service, active_pid, navigate)
    elif current_page == "Upload Scripts":
        render_upload(service, active_pid, navigate)
    elif current_page == "My Projects":
        render_projects(service, active_pid, navigate)
    elif current_page == "Script Library":
        render_library(service, active_pid, navigate)
    elif current_page == "AI Consistency Analysis":
        render_analysis(service, active_pid, navigate)
    elif current_page == "Ask AI":
        render_ask_ai(service, active_pid, navigate)
    elif current_page == "Contradiction Reports":
        render_reports(service, active_pid, navigate)
    elif current_page == "Timeline Analysis":
        render_timeline(service, active_pid, navigate)
    elif current_page == "Character Tracker":
        render_characters(service, active_pid, navigate)
    elif current_page == "Object Tracker":
        render_objects(service, active_pid, navigate)
    elif current_page == "About the Project":
        render_about(service, navigate)
    elif current_page == "Settings":
        render_settings(service, navigate)


app=st.App(main)
if__name__=="__main__":
    app.run()

