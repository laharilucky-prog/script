"""Page 4: Script Library & Detailed Scene Viewer."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import make_empty_state, render_page_banner


def render_library(service: SceneWiseService, active_project_id: str | None, navigate) -> None:
    render_page_banner(
        "Script Library",
        "Browse every uploaded episode, inspect extracted scenes, reprocess embeddings, or manage project scripts.",
        image_file="banner.jpg",
        kicker="Archive & Scene Inspector",
    )

    projects = service.db.list_projects()
    if not projects:
        make_empty_state("No Scripts Uploaded", "Upload your first script to populate the Script Library.")
        return

    # Filters
    f1, f2, f3, f4 = st.columns([1.4, 1.3, 0.9, 0.8])
    with f1:
        proj_names = ["All Projects"] + [p.name for p in projects]
        default_idx = 0
        if active_project_id:
            for i, p in enumerate(projects, start=1):
                if p.id == active_project_id:
                    default_idx = i
                    break
        selected_pname = st.selectbox("Filter by Project", proj_names, index=default_idx)
        filter_pid = None if selected_pname == "All Projects" else projects[proj_names.index(selected_pname) - 1].id
    with f2:
        search_q = st.text_input("Search Scripts / Scenes", placeholder="Title, filename, character, location...")
    with f3:
        ep_filter = st.text_input("Episode #", placeholder="e.g., 2")
    with f4:
        view_mode = st.selectbox("Layout", ["Cards", "Table"])

    episodes = service.db.list_episodes(filter_pid)
    proj_lookup = {p.id: p.name for p in projects}

    # Apply search & episode filter
    if ep_filter.strip().isdigit():
        episodes = [e for e in episodes if e.episode_number == int(ep_filter.strip())]
    if search_q.strip():
        q = search_q.strip().lower()
        filtered = []
        for e in episodes:
            hay = f"{e.title} {e.filename} {proj_lookup.get(e.project_id,'')} {e.raw_excerpt}".lower()
            if q in hay:
                filtered.append(e)
            else:
                scs = service.db.list_scenes(e.project_id, episode_id=e.id)
                if any(q in f"{s.location} {' '.join(s.characters)} {' '.join(s.objects)} {s.raw_text}".lower() for s in scs):
                    filtered.append(e)
        episodes = filtered

    if not episodes:
        make_empty_state("No Matching Episodes", "Try clearing your search filters or upload a new script.")
        return

    if view_mode == "Table":
        rows = [
            {
                "Project": proj_lookup.get(e.project_id, e.project_id),
                "Episode": f"EP{e.episode_number:02d}",
                "Title": e.title,
                "Scenes": e.scene_count,
                "Characters": e.character_count,
                "Type": e.file_type,
                "Uploaded": e.uploaded_at[:10],
                "Status": e.processing_status,
            }
            for e in episodes
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    st.markdown(f"#### {len(episodes)} Episode(s)")
    selected_ep_key = "library_selected_episode"

    for ep in episodes:
        ep_scenes = service.db.list_scenes(ep.project_id, episode_id=ep.id)
        chars = sorted({c for s in ep_scenes for c in s.characters})
        char_preview = ", ".join(chars[:6]) + (f" +{len(chars)-6}" if len(chars) > 6 else "")
        if view_mode == "Cards":
            st.markdown(
                f"""
                <div class="sw-card" style="padding:1.1rem 1.3rem;">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:8px;">
                        <div>
                            <span class="sw-pill sw-pill-teal">EP{ep.episode_number:02d}</span>
                            <span class="sw-pill sw-pill-grey">{html.escape(ep.file_type)}</span>
                            <span class="sw-pill sw-pill-lavender">{html.escape(proj_lookup.get(ep.project_id,''))}</span>
                            <h3 style="margin:0.3rem 0 0.25rem;font-size:1.22rem;">{html.escape(ep.title)}</h3>
                            <div style="font-size:0.83rem;color:#526769;">
                                {ep.scene_count} scene(s) · Characters: {html.escape(char_preview or 'None detected')} · Uploaded {html.escape(ep.uploaded_at[:10])}
                            </div>
                        </div>
                        <span class="sw-pill sw-pill-teal">{html.escape(ep.processing_status)}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        c1, c2, c3, c4 = st.columns([1.3, 1.1, 1.1, 2])
        with c1:
            if st.button(f"View Scenes (EP{ep.episode_number:02d})", key=f"lib_view_{ep.id}", type="primary", use_container_width=True):
                st.session_state[selected_ep_key] = (ep.project_id, ep.id)
        with c2:
            if st.button("Reprocess", key=f"lib_re_{ep.id}", use_container_width=True):
                msg = service.reindex_episode(ep.project_id, ep.id)
                st.toast(msg)
                st.success(msg)
        with c3:
            if st.button("Delete", key=f"lib_del_{ep.id}", use_container_width=True):
                st.session_state[f"confirm_del_ep_{ep.id}"] = True

        if st.session_state.get(f"confirm_del_ep_{ep.id}"):
            st.warning(f"Delete **EP{ep.episode_number:02d}: {ep.title}** and remove its vector index?")
            dc1, dc2, _ = st.columns([1, 1, 2])
            with dc1:
                if st.button("Confirm Delete", key=f"lib_cdel_{ep.id}", type="primary"):
                    service.delete_episode(ep.project_id, ep.id)
                    if st.session_state.get(selected_ep_key) == (ep.project_id, ep.id):
                        st.session_state.pop(selected_ep_key, None)
                    st.session_state.pop(f"confirm_del_ep_{ep.id}", None)
                    st.toast("Episode deleted.")
                    st.rerun()
            with dc2:
                if st.button("Cancel", key=f"lib_ccancel_{ep.id}"):
                    st.session_state.pop(f"confirm_del_ep_{ep.id}", None)
                    st.rerun()

    # Detailed Scene Viewer
    sel = st.session_state.get(selected_ep_key)
    if sel:
        spid, seid = sel
        ep_obj = service.db.get_episode(seid, spid)
        if ep_obj:
            st.markdown("---")
            st.markdown(f"### Detailed Scene Viewer — EP{ep_obj.episode_number:02d}: {ep_obj.title}")
            scenes = service.db.list_scenes(spid, episode_id=seid)
            for sc in scenes:
                with st.expander(f"{sc.scene_id} · {sc.location} ({sc.time_of_day})", expanded=(len(scenes) <= 4)):
                    meta_c1, meta_c2, meta_c3 = st.columns(3)
                    meta_c1.markdown(f"**Location:** {sc.location}")
                    meta_c2.markdown(f"**Time of Day:** {sc.time_of_day}")
                    meta_c3.markdown(f"**Timeline Marker:** {sc.timeline_marker or 'Not specified in script'}")

                    if sc.characters:
                        st.markdown("**Characters:** " + " ".join(f"`{c}`" for c in sc.characters))
                    if sc.objects:
                        st.markdown("**Objects:** " + " ".join(f"`{o}`" for o in sc.objects))
                    if sc.events:
                        st.markdown("**Key Events:**")
                        for ev in sc.events:
                            st.markdown(f"- {ev}")
                    if sc.dialogue:
                        st.markdown("**Dialogue:**")
                        for d in sc.dialogue:
                            st.markdown(
                                f"""<div style="background:#F4F3E7;border-radius:10px;padding:0.45rem 0.75rem;margin-bottom:0.35rem;font-size:0.88rem;">
                                    <strong style="color:#4D8E8A;">{html.escape(d.character)}:</strong> {html.escape(d.line)}
                                </div>""",
                                unsafe_allow_html=True,
                            )
                    else:
                        st.text(sc.raw_text)
