"""Page 12: Settings, API Configuration, and System Health."""

from __future__ import annotations

import streamlit as st

from backend.config import mask_secret
from backend.rag_service import SceneWiseService
from backend.sample_data import seed_demo_project
from frontend.components import render_page_banner


def render_settings(service: SceneWiseService, navigate) -> None:
    render_page_banner(
        "Settings & System Status",
        "Manage API credentials securely, inspect Qdrant & embedding health, and configure your local workspace.",
        image_file="banner.jpg",
        kicker="Configuration & Security",
    )

    health = service.get_health()

    # Live Health Grid
    st.markdown("#### Live Component Status")
    s1, s2, s3, s4 = st.columns(4, gap="small")
    with s1:
        st.metric("Gemini 2.5 Flash", "Connected" if health.gemini_configured else "Demo Mode")
        st.caption(f"Model: `{health.gemini_model}`")
    with s2:
        st.metric("Qdrant Vector DB", health.qdrant_mode.title())
        st.caption(health.qdrant_detail)
    with s3:
        st.metric("Embeddings", health.embedding_backend.title())
        st.caption(health.embedding_detail)
    with s4:
        st.metric("SQLite Database", "Ready" if health.sqlite_ready else "Initializing")
        st.caption(f"Path: `{service.config.sqlite_path.name}`")

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    c_left, c_right = st.columns(2, gap="medium")
    with c_left:
        with st.container(border=True):
            st.markdown("#### Google Gemini API Key (Session Only)")
            st.caption(
                "For security, keys entered here stay strictly in your active Python session memory "
                "and are never written to source files or exposed in frontend HTML. For persistent setup, "
                "place `GEMINI_API_KEY` inside your `.env` file."
            )
            st.markdown(f"**Active key status:** `{mask_secret(service.config.gemini_api_key)}`")
            with st.form("gemini_key_form"):
                new_key = st.text_input("GEMINI_API_KEY", type="password", placeholder="AIza...")
                b1, b2 = st.columns(2)
                with b1:
                    apply_btn = st.form_submit_button("Apply Key for Session", type="primary", use_container_width=True)
                with b2:
                    clear_btn = st.form_submit_button("Clear Session Key", use_container_width=True)
                if apply_btn and new_key.strip():
                    st.session_state["session_gemini_key"] = new_key.strip()
                    st.toast("Session Gemini API key applied!")
                    st.rerun()
                if clear_btn:
                    st.session_state.pop("session_gemini_key", None)
                    st.toast("Session API key cleared.")
                    st.rerun()

        with st.container(border=True):
            st.markdown("#### Environment Defaults")
            st.markdown(
                f"""
- **Qdrant Collection:** `{service.config.qdrant_collection}`
- **Embedding Model:** `{service.config.embedding_model}`
- **Max Upload Size:** `{service.config.max_upload_mb} MB`
- **Allow Demo Mode:** `{service.config.allow_demo_mode}`
                """
            )

    with c_right:
        with st.container(border=True):
            st.markdown("#### Local Workspace Profile")
            user = service.db.get_user()
            with st.form("settings_profile_form"):
                name = st.text_input("Name", value=user.get("name", "Studio Workspace"))
                email = st.text_input("Email", value=user.get("email", ""))
                role = st.text_input("Role", value=user.get("role", "Script Editor"))
                if st.form_submit_button("Save Profile", type="primary"):
                    service.db.update_user(name, email, role)
                    st.toast("Profile updated!")
                    st.rerun()

        with st.container(border=True):
            st.markdown("#### Workspace Data Management")
            st.caption("Load the clearly labelled Demo Sample project (*The Glass Meridian*) or wipe all local workspace data.")
            d1, d2 = st.columns(2)
            with d1:
                if st.button("Load Demo Sample", use_container_width=True):
                    created = seed_demo_project(service.db, service.vector_store)
                    if created:
                        st.toast("Demo Sample series loaded!")
                        st.rerun()
                    else:
                        st.info("Demo Sample project is already present.")
            with d2:
                if st.button("Reset Workspace", use_container_width=True):
                    st.session_state["confirm_reset_ws"] = True

            if st.session_state.get("confirm_reset_ws"):
                st.warning("This permanently deletes all local projects, episodes, reports, chat history, and Qdrant vectors.")
                rc1, rc2 = st.columns(2)
                with rc1:
                    if st.button("Confirm Full Reset", type="primary", key="set_confirm_reset"):
                        for p in service.db.list_projects():
                            service.vector_store.delete_project(p.id)
                        service.db.reset_database()
                        st.session_state["active_project_id"] = None
                        st.session_state["confirm_reset_ws"] = False
                        st.toast("Workspace reset complete.")
                        st.rerun()
                with rc2:
                    if st.button("Cancel", key="set_cancel_reset"):
                        st.session_state["confirm_reset_ws"] = False
                        st.rerun()
