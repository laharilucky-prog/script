"""Page 1: Landing Page for SCENEWISE – AI Script Continuity Analyzer."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import get_image_data_uri
from frontend.styles import PALETTE


def render_landing(service: SceneWiseService, navigate) -> None:
    """Render the editorial pastel cinematic landing page."""
    # Top navigation bar
    nav_cols = st.columns([2.2, 0.8, 0.9, 1.15, 0.8, 0.8, 1.35])
    with nav_cols[0]:
        st.markdown(
            """
            <div style="display:flex;align-items:center;gap:10px;padding-top:4px;">
                <div class="sw-brand-mark" style="width:34px;height:34px;font-size:17px;">S</div>
                <div>
                    <div class="sw-brand-text" style="font-size:1.08rem;">SCENEWISE</div>
                    <div class="sw-brand-sub" style="font-size:0.62rem;">Every scene matters.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with nav_cols[1]:
        if st.button("Home", key="ln_home", use_container_width=True):
            st.session_state["landing_section"] = "home"
    with nav_cols[2]:
        if st.button("Features", key="ln_feat", use_container_width=True):
            st.session_state["landing_section"] = "features"
            st.components.v1.html(
                "<script>const el=window.parent.document.getElementById('sw-features');if(el)el.scrollIntoView({behavior:'smooth'});</script>",
                height=0,
            )
    with nav_cols[3]:
        if st.button("How It Works", key="ln_how", use_container_width=True):
            st.session_state["landing_section"] = "how"
            st.components.v1.html(
                "<script>const el=window.parent.document.getElementById('sw-how');if(el)el.scrollIntoView({behavior:'smooth'});</script>",
                height=0,
            )
    with nav_cols[4]:
        if st.button("About", key="ln_about", use_container_width=True):
            navigate("About the Project")
    with nav_cols[5]:
        if st.button("Login", key="ln_login", use_container_width=True):
            st.session_state["show_login_panel"] = not st.session_state.get("show_login_panel", False)
    with nav_cols[6]:
        if st.button("Get Started →", key="ln_start", type="primary", use_container_width=True):
            navigate("Dashboard")

    # Optional inline Login / Workspace Profile Panel
    if st.session_state.get("show_login_panel"):
        with st.container(border=True):
            lcol1, lcol2 = st.columns([2, 1])
            with lcol1:
                st.markdown("#### Workspace Sign-In (Local Studio Profile)")
                st.caption("SceneWise stores scripts locally inside your isolated workspace database—no third-party account required.")
                user = service.db.get_user()
                with st.form("landing_login_form"):
                    u_name = st.text_input("Editor / Writer Name", value=user.get("name", "Studio Workspace"))
                    u_email = st.text_input("Email (optional)", value=user.get("email", ""))
                    u_role = st.selectbox(
                        "Role",
                        ["Showrunner & Script Editor", "Screenwriter", "Script Supervisor", "Producer"],
                        index=0,
                    )
                    submitted = st.form_submit_button("Enter SceneWise Studio", type="primary")
                    if submitted:
                        service.db.update_user(u_name, u_email, u_role)
                        st.session_state["show_login_panel"] = False
                        st.toast(f"Welcome back, {u_name}!")
                        navigate("Dashboard")
            with lcol2:
                uri = get_image_data_uri("reel.jpg")
                if uri:
                    st.markdown(
                        f'<div class="sw-img-frame" style="height:220px;"><img src="{uri}" alt="SceneWise studio"/></div>',
                        unsafe_allow_html=True,
                    )

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    # HERO SECTION
    hero_uri = get_image_data_uri("hero.jpg")
    studio_uri = get_image_data_uri("studio.jpg")
    threads_uri = get_image_data_uri("threads.jpg")

    h_left, h_right = st.columns([1.15, 1], gap="large")
    with h_left:
        st.markdown(
            """
            <div style="padding:1.4rem 0.4rem 0.6rem;">
                <div class="sw-hero-kicker">✦ AI-POWERED SCRIPT CONTINUITY &amp; RAG ANALYZER</div>
                <h1 class="sw-hero-title">Your Story Deserves<br/>Perfect <span class="sw-editorial-italic" style="color:#4D8E8A;">Continuity.</span></h1>
                <p class="sw-hero-sub">
                    An intelligent AI-powered script analysis platform that detects narrative inconsistencies,
                    tracks characters, follows every prop, and keeps every episode connected—using
                    <strong>Retrieval-Augmented Generation</strong> and <strong>Gemini 2.5 Flash</strong>.
                </p>
                <div class="sw-float-strip">
                    <span class="sw-float-chip">🎬 Multi-Episode RAG</span>
                    <span class="sw-float-chip" style="animation-delay:0.8s;">🧩 Character &amp; Prop Graphs</span>
                    <span class="sw-float-chip" style="animation-delay:1.6s;">⏱ Timeline Verification</span>
                    <span class="sw-float-chip" style="animation-delay:2.2s;">✦ Scene-Cited Reports</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1.1, 1.1, 0.8])
        with cta1:
            if st.button("Start Analyzing", key="hero_cta_start", type="primary", use_container_width=True):
                navigate("Upload Scripts")
        with cta2:
            if st.button("Explore Features", key="hero_cta_explore", use_container_width=True):
                navigate("Dashboard")

        stats = service.db.get_project_stats()
        st.markdown(
            f"""
            <div style="display:flex;gap:1.8rem;margin-top:1.4rem;flex-wrap:wrap;padding-left:0.4rem;">
                <div><div style="font-family:'Playfair Display',serif;font-size:1.55rem;font-weight:700;color:{PALETTE['teal_dark']};">6</div><div style="font-size:0.78rem;color:{PALETTE['ink_muted']};">Analysis Dimensions</div></div>
                <div><div style="font-family:'Playfair Display',serif;font-size:1.55rem;font-weight:700;color:{PALETTE['ink']};">{stats['episodes']}</div><div style="font-size:0.78rem;color:{PALETTE['ink_muted']};">Episodes Ready</div></div>
                <div><div style="font-family:'Playfair Display',serif;font-size:1.55rem;font-weight:700;color:{PALETTE['ink']};">{stats['scenes']}</div><div style="font-size:0.78rem;color:{PALETTE['ink_muted']};">Indexed Scenes</div></div>
                <div><div style="font-family:'Playfair Display',serif;font-size:1.55rem;font-weight:700;color:{PALETTE['coral']};">4</div><div style="font-size:0.78rem;color:{PALETTE['ink_muted']};">File Formats (JSON/TXT/PDF/DOCX)</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with h_right:
        if hero_uri:
            st.markdown(
                f"""
                <div class="sw-img-frame" style="height:280px;margin-bottom:12px;">
                    <img src="{hero_uri}" alt="SceneWise pastel cinematic desk"/>
                </div>
                """,
                unsafe_allow_html=True,
            )
        sub_l, sub_r = st.columns(2, gap="small")
        with sub_l:
            if studio_uri:
                st.markdown(
                    f'<div class="sw-img-frame" style="height:142px;"><img src="{studio_uri}" alt="Storyboard studio"/></div>',
                    unsafe_allow_html=True,
                )
        with sub_r:
            if threads_uri:
                st.markdown(
                    f'<div class="sw-img-frame" style="height:142px;"><img src="{threads_uri}" alt="Narrative story wall"/></div>',
                    unsafe_allow_html=True,
                )

    st.markdown("<div id='sw-features' style='height:2rem;'></div>", unsafe_allow_html=True)

    # FEATURES SECTION
    st.markdown(
        """
        <div style="text-align:center;margin-bottom:1.4rem;">
            <div class="sw-hero-kicker">Crafted for Writers' Rooms &amp; Script Supervisors</div>
            <h2 style="font-size:2.1rem;margin:0.2rem 0 0.4rem;">Every Detail, Connected Across Every Episode</h2>
            <p style="color:#4A5F61;max-width:620px;margin:0 auto;font-size:0.98rem;">
                SceneWise combines semantic vector retrieval with structured AI reasoning so subtle contradictions
                surface before cameras roll.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    features = [
        ("🎭", PALETTE["lavender_bg"], "Character Consistency", "Track character personalities, relationships, knowledge states, and actions across episodes."),
        ("🔑", PALETTE["coral_bg"], "Object Continuity", "Track objects, ownership transfers, appearances, and disappearances across scenes."),
        ("⏱", PALETTE["periwinkle_bg"], "Timeline Verification", "Detect chronological conflicts and out-of-sequence events using explicit script markers."),
        ("📖", PALETTE["soft_pink_bg"], "Storyline Analysis", "Identify contradictions in dialogues, promises, plot developments, and narrative arcs."),
        ("✦", PALETTE["teal_soft"], "AI-Powered Detection", "Combine LlamaIndex, Qdrant, BAAI/bge-small-en-v1.5 embeddings, and Gemini 2.5 Flash."),
        ("💡", "#EFF3F3", "Smart Suggestions", "Receive evidence-grounded explanations distinguishing confirmed contradictions from possible issues."),
    ]
    for row_start in (0, 3):
        cols = st.columns(3, gap="medium")
        for idx, col in enumerate(cols):
            icon, bg, title, desc = features[row_start + idx]
            with col:
                st.markdown(
                    f"""
                    <div class="sw-feature-card">
                        <div class="sw-feature-icon" style="background:{bg};">{icon}</div>
                        <div class="sw-feature-title">{html.escape(title)}</div>
                        <p class="sw-feature-desc">{html.escape(desc)}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<div id='sw-how' style='height:2.2rem;'></div>", unsafe_allow_html=True)

    # HOW IT WORKS SECTION
    st.markdown(
        """
        <div style="text-align:center;margin-bottom:1.3rem;">
            <div class="sw-hero-kicker">End-to-End RAG Architecture</div>
            <h2 style="font-size:2rem;margin:0.2rem 0 0.4rem;">How SceneWise Works</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )

    steps = [
        ("1", PALETTE["teal"], "Upload Scripts", "Add JSON, TXT, PDF, or DOCX episodes inside an isolated project."),
        ("2", PALETTE["blue_grey"], "Process Scenes", "Extract scenes, locations, characters, dialogue, props, and markers."),
        ("3", PALETTE["periwinkle"], "Retrieve Context", "Hybrid semantic + exact entity search via Qdrant & LlamaIndex."),
        ("4", PALETTE["lavender"], "AI Analysis", "Gemini 2.5 Flash audits cross-episode narrative consistency."),
        ("5", PALETTE["coral"], "Contradiction Report", "Review cited evidence, severity levels, fixes, and export reports."),
    ]
    scols = st.columns(5, gap="small")
    for col, (num, color, title, desc) in zip(scols, steps):
        with col:
            st.markdown(
                f"""
                <div class="sw-step">
                    <div class="sw-step-num" style="background:{color};">{num}</div>
                    <div style="font-family:'Playfair Display',serif;font-weight:600;font-size:1rem;color:#223335;margin-bottom:0.3rem;">{html.escape(title)}</div>
                    <div style="font-size:0.8rem;color:#4A5F61;line-height:1.45;">{html.escape(desc)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:2.2rem;'></div>", unsafe_allow_html=True)

    # FINAL CTA BANNER
    banner_uri = get_image_data_uri("banner.jpg")
    bg_css = f"background-image:url('{banner_uri}');background-size:cover;background-position:center;" if banner_uri else ""
    st.markdown(
        f"""
        <div class="sw-hero" style="text-align:center;{bg_css}padding:2.5rem 2rem;">
            <div style="background:rgba(250,249,241,0.88);border-radius:20px;padding:1.8rem 1.4rem;max-width:680px;margin:0 auto;border:1px solid rgba(207,216,213,0.8);">
                <div class="sw-hero-kicker">Tagline · Every scene matters. Every detail connects.</div>
                <h2 style="font-size:2.1rem;margin:0.3rem 0 0.5rem;">Create Stories Without Continuity Errors.</h2>
                <p style="color:#4A5F61;margin:0 auto 0.2rem;font-size:0.96rem;">
                    Jump into the live control room with our sample mystery series, or upload your own scripts in seconds.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns([1.2, 1, 1.2])
    with c2:
        if st.button("Start Your Analysis →", key="final_cta_btn", type="primary", use_container_width=True):
            navigate("Dashboard")

    st.markdown(
        """
        <div style="text-align:center;font-size:0.8rem;color:#677B7D;padding:1.2rem 0 0.5rem;">
            SCENEWISE · AI Script Continuity &amp; Narrative Consistency Analyzer · Built with Streamlit, LlamaIndex, Qdrant, BGE-small &amp; Gemini 2.5 Flash
        </div>
        """,
        unsafe_allow_html=True,
    )
