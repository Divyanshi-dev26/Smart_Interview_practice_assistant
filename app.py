"""Smart Interview Practice Assistant — Dynamic AI-Assisted & Proctored Streamlit App."""

from __future__ import annotations

import html
import os
import time
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from database.db import DatabaseManager
from modules.ai_interviewer import (
    build_question_intro,
    generate_assistant_hint,
    generate_followup_prompt,
    record_and_get_dialogue,
)
from modules.authentication import (
    authenticate_user,
    register_user,
    sync_users_from_file,
)
from modules.interview_engine import InterviewSessionEngine
from modules.performance import (
    compute_user_performance_summary,
    get_user_sessions_dataframe,
    seed_demo_practice_history,
)
from modules.proctor_component import render_proctor_assistant
from modules.question_bank import (
    DIFFICULTIES,
    EXPERIENCE_LEVELS,
    ROLES,
    ensure_question_bank_seeded,
)
from modules.question_generator import is_ai_configured
from modules.report_generator import (
    build_session_report,
    render_report_html,
    render_report_markdown,
    save_report_markdown,
)
from modules.resume_analyzer import analyze_resume_text, extract_text_from_resume
from modules.speech_to_text import is_speech_recognition_available, transcribe_audio_bytes
from modules.ui_theme import (
    build_donut_gauge,
    build_rubric_radar_chart,
    compact_html,
    get_ai_robot_svg,
    get_waveform_svg,
    inject_custom_theme,
    render_feature_grid,
    render_hero,
    render_interview_header,
    render_motivational_banner,
    render_pills,
    render_recent_activity,
    render_result_showcase,
    render_resume_upload_hero,
    render_score_banner,
    render_sidebar_brand,
    render_sidebar_promo,
    render_topbar,
    score_band,
)

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
LOGO_PATH = PROJECT_ROOT / "assets" / "logo.png"
REPORTS_DIR = PROJECT_ROOT / "reports"

PAGES = [
    "Home / Dashboard",
    "Interview Setup",
    "Interview Room",
    "Session Report",
    "History",
    "Question Bank",
    "Resume Analysis",
    "Login / Register",
]

ROLE_DESCRIPTIONS = {
    "Python Developer": "Data structures, OOP, decorators, generators, concurrency (GIL/asyncio), and memory management.",
    "Web Developer": "Semantic HTML, CSS Box Model, JS event loop, REST APIs, CORS/XSS/CSRF, React, and Web Performance.",
    "Data Analyst": "SQL joins & window functions, statistics, A/B testing, outlier handling, Pandas, and KPI diagnostics.",
    "Java Developer": "JVM/JRE/JDK, Collections & HashMap internals, SOLID design, Spring Boot DI, Streams, and concurrency.",
    "HR / Behavioural": "STAR-structured communication, teamwork, ownership, conflict resolution, and deadline trade-offs.",
}


@st.cache_resource
def get_seeded_database(db_path_str: str, users_file_str: str = "") -> DatabaseManager:
    """Initialize SQLite schema, seed questions, and sync saved user accounts."""
    db = DatabaseManager(db_path=db_path_str or None)
    ensure_question_bank_seeded(db)
    sync_users_from_file(db, users_file_str or None)
    return db


def _load_user_resume_defaults(db: DatabaseManager, user_id: int) -> None:
    profile = db.get_latest_resume_profile(user_id)
    if profile:
        st.session_state.focus_skills = profile["detected_skills"]
        if profile["recommended_roles"]:
            st.session_state.preferred_role = profile["recommended_roles"][0]
        st.session_state.resume_analysis = {
            "detected_skills": profile["detected_skills"],
            "recommended_roles": profile["recommended_roles"],
            "recommended_topics": profile["recommended_topics"],
            "skills_by_role": {},
        }


def init_session_state(db: DatabaseManager) -> None:
    """Initialize Streamlit session defaults cleanly and hydrate persisted user state."""
    if "user" not in st.session_state:
        st.session_state.user = None
    if "page" not in st.session_state:
        st.session_state.page = "Home / Dashboard"
    if "active_session_id" not in st.session_state:
        st.session_state.active_session_id = None
    if "active_questions" not in st.session_state:
        st.session_state.active_questions = []
    if "current_q_index" not in st.session_state:
        st.session_state.current_q_index = 0
    if "question_started_at" not in st.session_state:
        st.session_state.question_started_at = time.time()
    if "last_evaluation" not in st.session_state:
        st.session_state.last_evaluation = None
    if "last_report_session_id" not in st.session_state:
        st.session_state.last_report_session_id = None
    if "proctor_required" not in st.session_state:
        st.session_state.proctor_required = True
    if "proctor_verified" not in st.session_state:
        st.session_state.proctor_verified = False
    if "last_proctor_nonce" not in st.session_state:
        st.session_state.last_proctor_nonce = 0
    if "terminated_reason" not in st.session_state:
        st.session_state.terminated_reason = None
    if "spoken_intro_keys" not in st.session_state:
        st.session_state.spoken_intro_keys = set()
    if "resume_analysis" not in st.session_state:
        st.session_state.resume_analysis = None
    if "focus_skills" not in st.session_state:
        st.session_state.focus_skills = []
    if "preferred_role" not in st.session_state:
        st.session_state.preferred_role = ROLES[0]
    current_uid = st.session_state.user["user_id"] if st.session_state.user else None
    if "hydrated_user_id" not in st.session_state or st.session_state.hydrated_user_id != current_uid:
        st.session_state.hydrated_user_id = current_uid
        if current_uid is not None:
            _load_user_resume_defaults(db, current_uid)
    if "allow_external_ai" not in st.session_state:
        st.session_state.allow_external_ai = os.getenv("ALLOW_EXTERNAL_AI", "false").lower() == "true"


def navigate_to(page_name: str) -> None:
    """Switch active page cleanly."""
    st.session_state.page = page_name


def render_sidebar(db: DatabaseManager) -> None:
    """Render navigation sidebar, account status, and privacy controls."""
    with st.sidebar:
        render_sidebar_brand()

        user = st.session_state.user
        if not user:
            st.warning("Not signed in — log in or sign up to start practicing.")
            if st.button("Log In / Sign Up", type="primary", use_container_width=True):
                navigate_to("Login / Register")
                st.rerun()
        else:
            st.success(f"Signed in: **{user['username']}**")
            if st.button("Log out", use_container_width=True):
                st.session_state.user = None
                st.session_state.active_session_id = None
                st.session_state.last_evaluation = None
                st.session_state.proctor_verified = False
                st.session_state.resume_analysis = None
                st.session_state.focus_skills = []
                navigate_to("Home / Dashboard")
                st.rerun()

        if st.session_state.active_session_id and st.session_state.active_questions:
            idx = st.session_state.current_q_index + 1
            total = len(st.session_state.active_questions)
            st.warning(f"Active session in progress: **Q{idx} / {total}**")

        st.divider()
        current_idx = PAGES.index(st.session_state.page) if st.session_state.page in PAGES else 0
        chosen_page = st.radio(
            "Navigation",
            PAGES,
            index=current_idx,
            label_visibility="collapsed",
        )
        if chosen_page != st.session_state.page:
            st.session_state.page = chosen_page
            st.rerun()

        render_sidebar_promo()
        st.divider()
        with st.expander("Privacy & Optional AI Settings"):
            consent = st.checkbox(
                "Allow optional external AI API (requires OPENAI_API_KEY in .env)",
                value=st.session_state.allow_external_ai,
                help="When unchecked or offline, all questions and scoring run 100% locally.",
            )
            st.session_state.allow_external_ai = consent
            if is_ai_configured(consent):
                st.caption("External AI enhancement: **Enabled**")
            else:
                st.caption("Mode: **100% Local NLP & SQLite**")
            st.caption(
                "All sessions, answers, rubric scores, AI dialogue, resume skills, and proctor "
                "integrity events are stored in local SQLite. Camera/mic/screen streams run in "
                "your browser and video/audio frames are never recorded to disk."
            )

        st.caption(
            "⚠️ **Practice Notice:** Scores provide study guidance only—not a hiring decision "
            "or a measure of personal worth."
        )


def render_home_dashboard(db: DatabaseManager) -> None:
    """Home / Dashboard page with hero banner, KPIs, recent activity, and charts."""
    st.header("AI-Assisted Mock Interview & Performance Analysis")
    render_hero(
        badge="Practice • Analyze • Improve • Succeed",
        title="Smart Interview Practice Assistant",
        subtitle=(
            "Practice role-specific technical and behavioural interviews with a live AI Proctor, "
            "explainable NLP rubric scoring, resume skill matching, and real-time analytics."
        ),
    )

    col_cta1, col_cta2, col_cta3 = st.columns(3)
    user = st.session_state.user
    if not user:
        with col_cta1:
            if st.button("Log In / Sign Up to Start", type="primary", use_container_width=True):
                navigate_to("Login / Register")
                st.rerun()
        with col_cta2:
            if st.button("Interview Setup (Login Required)", use_container_width=True):
                navigate_to("Interview Setup")
                st.rerun()
        with col_cta3:
            if st.button("Resume Analysis (Login Required)", use_container_width=True):
                navigate_to("Resume Analysis")
                st.rerun()

        render_feature_grid(
            [
                ("Live AI Proctor & Voice", "Speaks questions aloud, listens via mic, and protects integrity across cam, mic, and screen-share."),
                ("Explainable NLP Rubric", "TF-IDF relevance + synonym concept coverage + depth & clarity scoring with instant tips."),
                ("100% Dynamic Persistence", "Custom question bank CRUD, saved resume skill profiles, dialogue logs, and printable reports."),
            ]
        )
        st.info(
            "**Welcome!** Sign up once to save your account securely on disk (`data/users_store.json` + SQLite). "
            "On every future visit, simply log in directly to access **Interview Setup**, **Resume Analysis**, "
            "**Question Bank**, and your **Performance History**."
        )
    else:
        with col_cta1:
            if st.button("Start Mock Interview →", type="primary", use_container_width=True):
                navigate_to("Interview Setup")
                st.rerun()
        with col_cta2:
            if st.button("Resume Analyzer", use_container_width=True):
                navigate_to("Resume Analysis")
                st.rerun()
        with col_cta3:
            if st.button("Question Bank", use_container_width=True):
                navigate_to("Question Bank")
                st.rerun()

        st.divider()
        user_id = user["user_id"]
        summary = compute_user_performance_summary(db, user_id)
        sessions_df = get_user_sessions_dataframe(db, user_id)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Overall Score", f"{summary['average_score']:.1f} / 100")
        m2.metric("Completed Sessions", summary["total_sessions"])
        m3.metric("Best Score", f"{summary['best_score']:.1f} / 100")
        m4.metric("Questions Answered", summary["total_questions_answered"])

        if sessions_df.empty:
            render_feature_grid(
                [
                    ("Live AI Proctor & Voice", "Speaks questions aloud, listens via mic, and protects integrity across cam, mic, and screen-share."),
                    ("Explainable NLP Rubric", "TF-IDF relevance + synonym concept coverage + depth & clarity scoring with instant tips."),
                    ("100% Dynamic Persistence", "Custom question bank CRUD, saved resume skill profiles, dialogue logs, and printable reports."),
                ]
            )
            st.info(
                "No completed practice sessions yet. Start a mock interview above, or load 3 sample "
                "demo sessions to preview the analytics dashboard for a viva/demo."
            )
            if st.button("Load Sample Demo History (3 Sessions)"):
                created = seed_demo_practice_history(db, user_id)
                st.success(f"Created {created} evaluated sample sessions. You can delete them anytime in History.")
                st.rerun()
        else:
            chart_col1, chart_col2 = st.columns([1.35, 1.0], gap="medium")
            with chart_col1:
                fig_trend = px.area(
                    sessions_df,
                    x="session_label",
                    y="overall_score",
                    markers=True,
                    title="📈 Performance Overview",
                    labels={"session_label": "Session", "overall_score": "Score (0–100)"},
                )
                fig_trend.update_traces(
                    line=dict(color="#22D3EE", width=3),
                    marker=dict(size=9, color="#06B6D4", line=dict(color="#FFFFFF", width=1.5)),
                    fillcolor="rgba(6, 182, 212, 0.18)",
                )
                fig_trend.update_layout(
                    title=dict(font=dict(color="#F0FDFA", size=15)),
                    yaxis=dict(range=[0, 105], gridcolor="rgba(34,211,238,0.14)", color="#BAE6FD"),
                    xaxis=dict(gridcolor="rgba(34,211,238,0.08)", color="#BAE6FD"),
                    paper_bgcolor="rgba(6, 24, 44, 0.76)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=20, r=20, t=48, b=25),
                    height=330,
                )
                st.plotly_chart(fig_trend, use_container_width=True)

            with chart_col2:
                recent_items: list[dict[str, str]] = []
                latest_rows = sessions_df.iloc[::-1].head(2)
                for _, row in latest_rows.iterrows():
                    recent_items.append(
                        {
                            "tone": "green",
                            "icon": "✔",
                            "title": f"Mock Interview Completed ({row['role']})",
                            "subtitle": f"Score: {float(row['overall_score']):.0f}/100 • {row['difficulty']}",
                        }
                    )
                if st.session_state.resume_analysis:
                    sk_cnt = len(st.session_state.resume_analysis.get("detected_skills", []))
                    recent_items.append(
                        {
                            "tone": "blue",
                            "icon": "ℹ",
                            "title": "Resume Analyzed",
                            "subtitle": f"Skills Matched: {sk_cnt} • Ready for tailored practice",
                        }
                    )
                recent_items.append(
                    {
                        "tone": "purple",
                        "icon": "★",
                        "title": "Personal Best Milestone",
                        "subtitle": f"Peak Score: {summary['best_score']:.0f}/100 across {summary['total_sessions']} session(s)",
                    }
                )
                render_recent_activity(recent_items)
                if st.button("View All History →", use_container_width=True):
                    navigate_to("History")
                    st.rerun()

            r_col1, r_col2 = st.columns([1.05, 1.0], gap="medium")
            with r_col1:
                fig_radar = build_rubric_radar_chart(
                    summary["rubric_averages"],
                    title="Average Rubric Profile",
                )
                st.plotly_chart(fig_radar, use_container_width=True)
            with r_col2:
                if summary["top_missed_concepts"]:
                    st.subheader("Top Concepts to Revisit")
                    missed_df = pd.DataFrame(
                        summary["top_missed_concepts"],
                        columns=["Concept", "Times Missed"],
                    )
                    st.dataframe(missed_df, use_container_width=True, hide_index=True)

    with st.expander("How the Explainable NLP Evaluation Rubric Works"):
        r1, r2, r3, r4 = st.columns(4)
        r1.markdown("**Relevance (30%)**\n\nTF-IDF cosine similarity + token recall against the question & reference outline.")
        r2.markdown("**Concept Coverage (30%)**\n\nSynonym-aware matching across expected key ideas; flags missing concepts.")
        r3.markdown("**Completeness (20%)**\n\nChecks explanation depth, causal reasoning, and concrete examples.")
        r4.markdown("**Clarity & Structure (20%)**\n\nAssesses sentence pacing, logical transitions, and keyword-stuffing guards.")


def render_login_register(db: DatabaseManager, redirect_page: str = "Home / Dashboard") -> None:
    """Cohesive cosmic glassmorphic split-layout Login / Sign Up Studio."""
    col_brand, col_form = st.columns([1.08, 1.0], gap="large")

    with col_brand:
        dest_note = (
            f"Your AI Interview Buddy — sign in or create an account to unlock {redirect_page}."
            if redirect_page != "Home / Dashboard"
            else "Practice realistic mock interviews, master technical concepts, and track your growth in one studio."
        )
        st.markdown(
            compact_html(f"""
            <div class="sia-auth-brand">
                <div>
                    <div class="sia-hero-badge">✨ AI-Powered Interview Studio</div>
                    <h2>Ace Every Interview<br/><span class="grad">With Smart AI</span></h2>
                    <p class="lead">{html.escape(dest_note)}</p>
                </div>
                <div style="display:flex;align-items:center;gap:1.25rem;flex-wrap:wrap;margin:0.35rem 0 0.9rem 0;">
                    <div class="sia-robot-float">{get_ai_robot_svg(175)}</div>
                    <div style="flex:1;min-width:205px;">
                        <div class="sia-auth-feature-tile">
                            <span class="ic">🎙️</span>
                            <div><div class="t">Live AI Mock Interviews</div><div class="s">Voice prompts + cam/mic/screen proctor</div></div>
                        </div>
                        <div class="sia-auth-feature-tile">
                            <span class="ic">📊</span>
                            <div><div class="t">Instant Rubric Feedback</div><div class="s">Explainable NLP scoring &amp; tips</div></div>
                        </div>
                        <div class="sia-auth-feature-tile">
                            <span class="ic">📄</span>
                            <div><div class="t">Resume Skill Matching</div><div class="s">Tailored questions for your stack</div></div>
                        </div>
                    </div>
                </div>
                <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;padding-top:0.3rem;">
                    {render_pills([("Salted bcrypt", "sia-pill-green"), ("100% Local SQLite", "sia-pill-purple")])}
                    <div class="sia-handwritten" style="font-size:1.5rem;">Step Closer to<br/>Your Dream Job!</div>
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    with col_form:
        st.markdown(
            compact_html("""
            <div class="sia-auth-glass-anchor"></div>
            <div class="sia-auth-card-hdr">
                <div class="sia-auth-icon-ring">🎯</div>
                <div class="h">Welcome to AI Studio</div>
                <div class="s">Log in to continue your streak or create a free local account</div>
            </div>
            """),
            unsafe_allow_html=True,
        )

        tab_login, tab_register = st.tabs(["Login", "Sign Up (Create Account)"])

        with tab_login:
            with st.form("login_form"):
                identifier = st.text_input(
                    "Username or Email",
                    placeholder="Enter your email or username",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                )
                submitted = st.form_submit_button("Login to Studio →", type="primary", use_container_width=True)
            if submitted:
                ok, msg, user = authenticate_user(db, identifier, password)
                if ok and user:
                    st.session_state.user = user
                    _load_user_resume_defaults(db, user["user_id"])
                    st.success(msg)
                    navigate_to(redirect_page)
                    st.rerun()
                else:
                    st.error(msg)

        with tab_register:
            with st.form("register_form"):
                new_user = st.text_input(
                    "Username",
                    placeholder="3–30 characters (letters, numbers, underscores)",
                )
                new_email = st.text_input(
                    "Email Address",
                    placeholder="you@college.edu",
                )
                pcol1, pcol2 = st.columns(2)
                with pcol1:
                    new_pw = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Minimum 6 characters",
                    )
                with pcol2:
                    confirm_pw = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter password",
                    )
                reg_submitted = st.form_submit_button(
                    "Create Account",
                    type="primary",
                    use_container_width=True,
                )
            if reg_submitted:
                if new_pw != confirm_pw:
                    st.error("Passwords do not match.")
                else:
                    ok, msg, user = register_user(db, new_user, new_email, new_pw)
                    if ok and user:
                        st.session_state.user = user
                        _load_user_resume_defaults(db, user["user_id"])
                        st.success(msg)
                        navigate_to(redirect_page)
                        st.rerun()
                    else:
                        st.error(msg)

        st.markdown(
            compact_html("""
            <div class="sia-auth-footer-note">
                <span class="sia-auth-mini-badge">🔒 Encrypted bcrypt</span>
                <span class="sia-auth-mini-badge">💾 Saved Locally</span>
                <span class="sia-auth-mini-badge">🚀 Instant Access</span>
            </div>
            """),
            unsafe_allow_html=True,
        )


def render_interview_setup(db: DatabaseManager) -> None:
    """Interview Setup page to configure role, difficulty, proctoring, and skills."""
    st.header("Interview Setup")
    st.markdown(
        compact_html("""
        <div class="sia-glass-card" style="padding:0.95rem 1.25rem;">
            <div style="font-size:1rem;font-weight:700;color:#F8FAFC;">⚡ Configure Your Mock Interview Studio</div>
            <div style="font-size:0.85rem;color:#94A3B8;margin-top:2px;">
                Choose your target job role, difficulty, proctoring mode, and focus skills—all sessions and integrity logs persist in SQLite.
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    default_role_idx = (
        ROLES.index(st.session_state.preferred_role)
        if st.session_state.preferred_role in ROLES
        else 0
    )

    col1, col2 = st.columns(2)
    with col1:
        role = st.selectbox("Target Job Role", ROLES, index=default_role_idx)
        st.caption(ROLE_DESCRIPTIONS.get(role, ""))
        experience = st.selectbox("Experience Level", EXPERIENCE_LEVELS, index=1)
    with col2:
        difficulty = st.selectbox("Difficulty Level", DIFFICULTIES, index=0)
        available_cnt = len(db.get_questions(role=role, difficulty=difficulty))
        st.caption(f"{available_cnt} dynamic question(s) available for **{role} • {difficulty}**.")
        question_count = st.slider("Number of Questions", min_value=3, max_value=5, value=5)

    proctor_mode = st.checkbox(
        "Enable Strict Proctored AI Interview (Camera + Mic + Screen Share + Auto-Stop on Off/Split-Screen)",
        value=True,
        help="Requires Camera, Microphone, full Screen Share, and a full-width tab. Turning any off stops the session.",
    )

    input_mode = st.radio(
        "Preferred Answer Input Mode",
        ["Typed Answer", "Voice Audio + Editable Transcript"],
        horizontal=True,
    )

    default_focus = ", ".join(st.session_state.focus_skills)
    skills_input = st.text_input(
        "Optional Focus Skills (comma-separated, persisted from Resume Analysis)",
        value=default_focus,
        placeholder="e.g., OOP, SQL, Pandas, REST API",
    )

    use_ai_questions = st.checkbox(
        "Include optional AI-generated questions (falls back to local bank if unavailable)",
        value=False,
    )

    if st.button("Begin Mock Interview", type="primary"):
        focus_topics = [s.strip() for s in skills_input.split(",") if s.strip()]
        engine = InterviewSessionEngine(db)
        session_id, questions, status_note = engine.start_session(
            user_id=st.session_state.user["user_id"],
            role=role,
            difficulty=difficulty,
            experience_level=experience,
            question_count=question_count,
            focus_topics=focus_topics,
            use_ai_questions=use_ai_questions,
            allow_external_ai=st.session_state.allow_external_ai,
            proctor_enabled=proctor_mode,
        )
        st.session_state.active_session_id = session_id
        st.session_state.active_questions = questions
        st.session_state.current_q_index = 0
        st.session_state.question_started_at = time.time()
        st.session_state.last_evaluation = None
        st.session_state.proctor_required = proctor_mode
        st.session_state.proctor_verified = not proctor_mode
        st.session_state.last_proctor_nonce = 0
        st.session_state.terminated_reason = None
        st.session_state.spoken_intro_keys = set()
        st.session_state.input_mode_choice = "voice" if input_mode.startswith("Voice") else "text"
        st.session_state.setup_status_note = status_note
        navigate_to("Interview Room")
        st.rerun()


def _render_feedback_panel(evaluation: dict[str, Any], question: dict[str, Any]) -> None:
    """Display transparent rubric scores, SVG score ring, concept pills, chart, and tips."""
    st.subheader("Answer Feedback")
    band_label, band_class = score_band(evaluation["total_score"])

    render_score_banner(
        score=evaluation["total_score"],
        caption="Question Evaluation",
        title="Practice Score",
        pills=[(band_label, band_class), (f"{evaluation['word_count']} words", "sia-pill-blue")],
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Relevance (30%)", f"{evaluation['relevance_score']:.1f}")
    c2.metric("Coverage (30%)", f"{evaluation['coverage_score']:.1f}")
    c3.metric("Completeness (20%)", f"{evaluation['completeness_score']:.1f}")
    c4.metric("Clarity (20%)", f"{evaluation['clarity_score']:.1f}")

    fig_bar = go.Figure(
        go.Bar(
            x=[
                evaluation["relevance_score"],
                evaluation["coverage_score"],
                evaluation["completeness_score"],
                evaluation["clarity_score"],
            ],
            y=["Relevance", "Concept Coverage", "Completeness", "Clarity & Structure"],
            orientation="h",
            text=[
                f"{evaluation['relevance_score']:.1f}",
                f"{evaluation['coverage_score']:.1f}",
                f"{evaluation['completeness_score']:.1f}",
                f"{evaluation['clarity_score']:.1f}",
            ],
            textposition="auto",
            marker_color=["#06B6D4", "#0EA5E9", "#22D3EE", "#10B981"],
        )
    )
    fig_bar.update_layout(
        xaxis=dict(range=[0, 105], title="Score (0–100)"),
        yaxis=dict(autorange="reversed"),
        height=230,
        margin=dict(l=20, r=20, t=20, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.info(evaluation["summary"])

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("**Strengths**")
        for item in evaluation["strengths"]:
            st.markdown(f"- {item}")
        st.markdown("**Covered Concepts**")
        if evaluation["covered_concepts"]:
            pills = [(c, "sia-pill-green") for c in evaluation["covered_concepts"]]
            st.markdown(render_pills(pills), unsafe_allow_html=True)
        else:
            st.caption("None of the expected concepts were clearly matched yet.")

    with col_right:
        st.markdown("**Concepts to Revisit**")
        if evaluation["missing_concepts"]:
            pills = [(c, "sia-pill-amber") for c in evaluation["missing_concepts"]]
            st.markdown(render_pills(pills), unsafe_allow_html=True)
        else:
            st.success("All expected key concepts covered!")
        st.markdown("**Actionable Improvement Tip**")
        st.write(evaluation["improvement_tip"])

    if evaluation.get("ai_feedback"):
        st.markdown("**Optional AI Coaching Note**")
        st.write(evaluation["ai_feedback"])
        st.caption("AI-generated coaching text may be imperfect; treat it as supplemental guidance.")

    with st.expander("View Reference Answer Outline"):
        st.write(question["reference_outline"])


def _advance_or_finish_interview(
    db: DatabaseManager,
    session_id: int,
    idx: int,
    total: int,
) -> None:
    """Advance automatically to the next question or finalize and open Session Report."""
    if idx + 1 >= total:
        engine = InterviewSessionEngine(db)
        engine.finalize_session(session_id)
        st.session_state.last_report_session_id = session_id
        st.session_state.active_session_id = None
        st.session_state.active_questions = []
        st.session_state.current_q_index = 0
        st.session_state.last_evaluation = None
        st.session_state.proctor_verified = False
        navigate_to("Session Report")
        st.rerun()
    else:
        st.session_state.current_q_index += 1
        st.session_state.question_started_at = time.time()
        st.session_state.last_evaluation = None
        st.rerun()


def render_interview_room(db: DatabaseManager) -> None:
    """Interview Room with live AI Interviewer, Camera/Mic/Screen Proctor, 3-min timer, and auto-advance."""
    st.header("Interview Room")

    if st.session_state.terminated_reason:
        st.error(f"**Interview Stopped — Integrity Violation:** {st.session_state.terminated_reason}")
        st.write(
            "Your camera, microphone, screen sharing, or full-screen window state was interrupted during "
            "the proctored interview. This event has been saved to SQLite."
        )
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            if st.button("View Saved Session Report & Integrity Log", type="primary", use_container_width=True):
                st.session_state.terminated_reason = None
                navigate_to("Session Report")
                st.rerun()
        with col_t2:
            if st.button("Start New Interview Setup", use_container_width=True):
                st.session_state.terminated_reason = None
                navigate_to("Interview Setup")
                st.rerun()
        return

    session_id = st.session_state.active_session_id
    questions = st.session_state.active_questions

    if not session_id or not questions:
        st.info("No active interview session. Configure a practice session first.")
        if st.button("Go to Interview Setup", type="primary"):
            navigate_to("Interview Setup")
            st.rerun()
        return

    if st.session_state.get("setup_status_note"):
        st.caption(st.session_state.setup_status_note)

    banner_msg = st.session_state.pop("last_submitted_banner", None)
    if banner_msg:
        st.success(banner_msg)

    idx = st.session_state.current_q_index
    total = len(questions)
    question = questions[idx]
    proctor_required = bool(st.session_state.proctor_required)
    transcript_key = f"answer_draft_{session_id}_{idx}"
    if transcript_key not in st.session_state:
        st.session_state[transcript_key] = ""

    elapsed_sec = int(max(0, time.time() - st.session_state.get("question_started_at", time.time())))
    seconds_remaining = max(0, 180 - elapsed_sec)

    ai_intro = build_question_intro(idx + 1, total, question)
    intro_key = f"{session_id}_{idx}"
    if intro_key not in st.session_state.spoken_intro_keys:
        st.session_state.spoken_intro_keys.add(intro_key)
        db.save_assistant_message(
            session_id=session_id,
            speaker="ai_interviewer",
            message=ai_intro,
            question_id=question["question_id"],
        )

    proctor_event = render_proctor_assistant(
        session_id=session_id,
        question_index=idx + 1,
        question_text=question["question_text"],
        ai_prompt=ai_intro,
        proctor_required=proctor_required,
        session_active=True,
        proctor_verified=bool(st.session_state.proctor_verified),
        seconds_remaining=seconds_remaining,
        key=f"proctor_{session_id}",
    )

    if isinstance(proctor_event, dict) and proctor_event.get("session_id") == session_id:
        nonce = int(proctor_event.get("nonce", 0))
        if nonce > st.session_state.last_proctor_nonce:
            st.session_state.last_proctor_nonce = nonce
            evt_kind = proctor_event.get("event")
            engine = InterviewSessionEngine(db)
            if evt_kind == "proctor_ready":
                st.session_state.proctor_verified = True
                st.session_state.question_started_at = time.time()
                engine.log_proctor_ready(session_id)
                st.rerun()
            elif evt_kind == "violation":
                reason = str(proctor_event.get("reason", "Proctoring integrity check failed."))
                event_type = str(proctor_event.get("event_type", "PROCTOR_VIOLATION"))
                engine.abort_for_violation(session_id, event_type=event_type, reason=reason)
                st.session_state.terminated_reason = reason
                st.session_state.last_report_session_id = session_id
                st.session_state.active_session_id = None
                st.session_state.active_questions = []
                st.session_state.current_q_index = 0
                st.session_state.last_evaluation = None
                st.session_state.proctor_verified = False
                st.rerun()
            elif evt_kind == "transcript":
                spoken = str(proctor_event.get("text", "")).strip()
                if spoken:
                    existing = st.session_state[transcript_key].strip()
                    st.session_state[transcript_key] = f"{existing} {spoken}".strip() if existing else spoken
                    st.rerun()
            elif evt_kind == "time_up" and int(proctor_event.get("question_index", 0)) == idx + 1:
                extra_spoken = str(proctor_event.get("transcript", "")).strip()
                existing_draft = st.session_state[transcript_key].strip()
                final_answer = f"{existing_draft} {extra_spoken}".strip() if extra_spoken else existing_draft
                if final_answer:
                    try:
                        evaluation = engine.submit_answer(
                            session_id=session_id,
                            question=question,
                            answer_text=final_answer,
                            input_mode=st.session_state.get("input_mode_choice", "text"),
                            allow_external_ai=st.session_state.allow_external_ai,
                        )
                        st.session_state.last_submitted_banner = (
                            f"⏱️ 3:00 Time's Up on Question {idx + 1}! Your answer was auto-submitted "
                            f"(Score: {evaluation['total_score']:.1f}/100)."
                        )
                    except ValueError:
                        st.session_state.last_submitted_banner = (
                            f"⏱️ 3:00 Time's Up on Question {idx + 1} — moved automatically to the next question."
                        )
                else:
                    db.save_assistant_message(
                        session_id=session_id,
                        speaker="ai_interviewer",
                        message=f"3-minute timer expired on Question {idx + 1}; moved to next question.",
                        question_id=question["question_id"],
                    )
                    st.session_state.last_submitted_banner = (
                        f"⏱️ 3:00 Time's Up on Question {idx + 1} — moved automatically to the next question."
                    )
                _advance_or_finish_interview(db, session_id, idx, total)

    if proctor_required and not st.session_state.proctor_verified:
        st.warning(
            "Proctored Mode is active: click **Enable Cam, Mic & Screen Share** above and grant "
            "all three permissions with a full-width browser window to unlock Question 1."
        )
        st.markdown(
            compact_html("""
            <div class="sia-glass-card">
                <div class="sia-card-title"><span>🛡️ Pre-Interview Integrity &amp; Device Gate</span></div>
                <div class="sia-feature-grid" style="margin:0.4rem 0 0.75rem 0;">
                    <div class="sia-feature-card">
                        <div class="title">1. Camera Access</div>
                        <div class="desc">Verifies your live webcam feed in-browser (never saved to disk).</div>
                    </div>
                    <div class="sia-feature-card">
                        <div class="title">2. Microphone Access</div>
                        <div class="desc">Enables live mic monitoring and voice-to-text answer dictation.</div>
                    </div>
                    <div class="sia-feature-card">
                        <div class="title">3. Screen Share</div>
                        <div class="desc">Shares your screen to proceed into the active interview questions.</div>
                    </div>
                </div>
                <div style="font-size:0.84rem;color:#A5B4FC;">
                    After granting all 3 permissions above, the interview unlocks automatically (or click <strong>Proceed to Interview</strong>).
                    Requires <strong>http://localhost:8501</strong> in Chrome or Edge.
                </div>
            </div>
            """),
            unsafe_allow_html=True,
        )
        if st.button("Switch Session to Practice Mode (Unlock Answer Box Without Camera)", use_container_width=True):
            st.session_state.proctor_required = False
            st.session_state.proctor_verified = True
            st.session_state.question_started_at = time.time()
            db.log_proctor_event(session_id, "PROCTOR_BYPASSED", "User switched session to unproctored practice mode.")
            st.rerun()
        return

    render_interview_header("Mock Interview", idx + 1, total, is_live=proctor_required)
    st.progress((idx + (1 if st.session_state.last_evaluation else 0)) / total)
    pills_html = render_pills(
        [
            (f"Question {idx + 1} of {total}", "sia-pill-blue"),
            (question["role"], "sia-pill-purple"),
            (question["category"], "sia-pill-green"),
            (question["difficulty"], "sia-pill-amber"),
        ]
    )
    st.markdown(
        compact_html(f"""
        <div class="sia-question-card">
            {pills_html}
            <div class="sia-question-text">{html.escape(question['question_text'])}</div>
            <div style="margin-top:0.55rem;opacity:0.9;">{get_waveform_svg()}</div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    if question.get("category") == "Behavioural":
        st.caption("Tip: Structure your response using **STAR** (Situation, Task, Action, Result).")
    else:
        st.caption("Tip: Cover the core definition, **why** it matters or trade-offs, and a brief **example**.")

    if st.session_state.last_evaluation is None:
        default_mode_idx = 1 if st.session_state.get("input_mode_choice") == "voice" else 0
        chosen_mode = st.radio(
            "Choose how to deliver your answer",
            ["⌨️ Type Answer", "🎙️ Speak Answer (Live Mic)"],
            index=default_mode_idx,
            horizontal=True,
            key=f"ans_mode_{session_id}_{idx}",
        )
        st.session_state.input_mode_choice = "voice" if chosen_mode.startswith("🎙️") else "text"

        if st.session_state.input_mode_choice == "voice":
            st.markdown(
                compact_html("""
                <div class="sia-glass-card" style="padding:0.9rem 1.15rem;margin-bottom:0.75rem;">
                    <div style="font-size:0.95rem;font-weight:700;color:#F0FDFA;margin-bottom:0.25rem;">
                        🎙️ How to Speak Your Answer (Live Mic)
                    </div>
                    <div style="font-size:0.84rem;color:#BAE6FD;line-height:1.5;">
                        <strong>1.</strong> Click <strong>🎙️ Speak Answer (Live Mic)</strong> in the AI Studio bar above &nbsp;→&nbsp;
                        <strong>2.</strong> Speak clearly &nbsp;→&nbsp;
                        <strong>3.</strong> Click <strong>⏹️ Stop Dictation</strong> (or <strong>➕ Insert Spoken Text</strong>) to fill the answer box below automatically!
                    </div>
                </div>
                """),
                unsafe_allow_html=True,
            )
            if is_speech_recognition_available():
                with st.expander("Or Record / Upload Audio Clip (WAV / FLAC)", expanded=False):
                    audio_val = st.audio_input("Record your spoken answer") if hasattr(st, "audio_input") else None
                    uploaded_audio = st.file_uploader(
                        "Or upload a WAV/FLAC audio clip",
                        type=["wav", "flac", "aiff"],
                        key=f"audio_upload_{session_id}_{idx}",
                    )
                    chosen_audio = audio_val or uploaded_audio
                    if chosen_audio is not None and st.button("Transcribe Audio into Answer", key=f"transcribe_{session_id}_{idx}"):
                        audio_bytes = chosen_audio.getvalue()
                        fname = getattr(chosen_audio, "name", "recording.wav")
                        transcript, status_msg = transcribe_audio_bytes(audio_bytes, fname)
                        if transcript:
                            st.session_state[transcript_key] = transcript
                            st.success(status_msg)
                        else:
                            st.warning(status_msg)

        answer_text = st.text_area(
            "Your Answer",
            key=transcript_key,
            height=205,
            placeholder=(
                "Type your answer here—or click Speak Answer (Live Mic) above to fill this box automatically. "
                "You have 3:00 per question; submitting automatically moves to the next question."
            ),
        )
        word_cnt = len(answer_text.split()) if answer_text.strip() else 0
        rem_m, rem_s = divmod(seconds_remaining, 60)
        st.caption(
            f"Draft length: **{word_cnt} words** • Time remaining: **{rem_m:02d}:{rem_s:02d} / 03:00** "
            "(auto-advances when submitted or when 3:00 ends)"
        )

        bcol1, bcol2, bcol3 = st.columns([2.2, 1.2, 0.8])
        with bcol1:
            submit_clicked = st.button("Submit Answer", type="primary", use_container_width=True)
        with bcol2:
            hint_clicked = st.button("Ask AI Assistant for a Hint", use_container_width=True)
        with bcol3:
            st.button(
                "Clear Draft",
                use_container_width=True,
                on_click=lambda k=transcript_key: st.session_state.__setitem__(k, ""),
            )

        if hint_clicked:
            hint_text = generate_assistant_hint(
                question=question,
                current_draft=answer_text,
                allow_external_ai=st.session_state.allow_external_ai,
            )
            record_and_get_dialogue(
                db=db,
                session_id=session_id,
                speaker="ai_interviewer",
                message=hint_text,
                question_id=question["question_id"],
            )
            st.info(hint_text)

        if submit_clicked:
            if not answer_text or not answer_text.strip():
                st.error("Please enter an answer before submitting.")
            else:
                engine = InterviewSessionEngine(db)
                try:
                    evaluation = engine.submit_answer(
                        session_id=session_id,
                        question=question,
                        answer_text=answer_text,
                        input_mode=st.session_state.get("input_mode_choice", "text"),
                        allow_external_ai=st.session_state.allow_external_ai,
                    )
                    followup = generate_followup_prompt(
                        question=question,
                        evaluation=evaluation,
                        allow_external_ai=st.session_state.allow_external_ai,
                    )
                    db.save_assistant_message(
                        session_id=session_id,
                        speaker="ai_interviewer",
                        message=followup,
                        question_id=question["question_id"],
                    )
                    if idx + 1 >= total:
                        st.session_state.last_submitted_banner = (
                            f"✅ Question {idx + 1} Answer Delivered (Score: {evaluation['total_score']:.1f}/100) — Session Complete!"
                        )
                    else:
                        st.session_state.last_submitted_banner = (
                            f"✅ Question {idx + 1} Answer Delivered (Score: {evaluation['total_score']:.1f}/100) "
                            f"— Moving to Question {idx + 2} of {total}."
                        )
                    _advance_or_finish_interview(db, session_id, idx, total)
                except ValueError as exc:
                    st.error(str(exc))
    else:
        if st.session_state.last_evaluation.get("assistant_followup"):
            st.success(st.session_state.last_evaluation["assistant_followup"])
        _render_feedback_panel(st.session_state.last_evaluation, question)
        st.divider()
        is_last = idx + 1 >= total
        btn_label = "Finish Session & View Report" if is_last else "Next Question"
        if st.button(btn_label, type="primary"):
            if is_last:
                engine = InterviewSessionEngine(db)
                engine.finalize_session(session_id)
                st.session_state.last_report_session_id = session_id
                st.session_state.active_session_id = None
                st.session_state.active_questions = []
                st.session_state.current_q_index = 0
                st.session_state.last_evaluation = None
                st.session_state.proctor_verified = False
                navigate_to("Session Report")
                st.rerun()
            else:
                st.session_state.current_q_index += 1
                st.session_state.question_started_at = time.time()
                st.session_state.last_evaluation = None
                st.rerun()

    with st.expander("Live AI Assistant Dialogue Log (Persisted in SQLite)"):
        msgs = db.get_session_assistant_messages(session_id)
        for m in msgs:
            st.markdown(f"- **{m['speaker']}** ({m['created_at']}): {m['message']}")


def render_session_report(db: DatabaseManager) -> None:
    """Session Report page showing overall breakdown, proctor log, charts, and downloads."""
    st.header("Session Report")
    target_sid = st.session_state.last_report_session_id

    if not target_sid:
        sessions = db.get_user_sessions(st.session_state.user["user_id"], completed_only=True)
        if not sessions:
            st.info("No completed session reports yet. Complete a mock interview to view a report.")
            return
        target_sid = sessions[0]["session_id"]

    try:
        report = build_session_report(db, target_sid)
    except ValueError as exc:
        st.error(str(exc))
        return

    session = report["session"]
    avgs = report["component_averages"]
    band_label, band_class = score_band(float(report["overall_score"]))
    status = session.get("status", "COMPLETED")

    st.caption(
        "Practice guidance only — scores measure rubric alignment on this practice set, not employability."
    )
    if status == "STOPPED_VIOLATION":
        st.error(
            f"**Session Stopped Early (Proctoring Violation):** {session.get('termination_reason') or 'Integrity rule triggered'}"
        )

    render_score_banner(
        score=float(report["overall_score"]),
        caption=f"Session #{session['session_id']} Summary • {status}",
        title=f"{session['role']} ({session['difficulty']})",
        pills=[
            (band_label, band_class),
            (f"{report['questions_completed']} / {report['total_planned']} Questions", "sia-pill-purple"),
        ],
    )

    strengths_agg: list[str] = []
    missing_agg: list[str] = []
    for item in report.get("items", []):
        for s in item.get("feedback", {}).get("strengths", []):
            if s not in strengths_agg:
                strengths_agg.append(s)
        for m in item.get("missing_concepts", []):
            if m not in missing_agg:
                missing_agg.append(m)

    render_result_showcase(
        overall_score=float(report["overall_score"]),
        rubric_avgs={
            "Content Relevance": float(avgs.get("Relevance", 0.0)),
            "Technical Knowledge": float(avgs.get("Concept Coverage", 0.0)),
            "Completeness": float(avgs.get("Completeness", 0.0)),
            "Communication & Clarity": float(avgs.get("Clarity & Structure", 0.0)),
        },
        strengths=strengths_agg or ["Clear structured answers recorded"],
        improvements=[f"Review: {c}" for c in missing_agg],
        suggestion=report["suggested_next_step"],
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Practice Score", f"{report['overall_score']:.1f} / 100")
    c2.metric("Completed", f"{report['questions_completed']} of {report['total_planned']}")
    c3.metric("Relevance Avg", f"{avgs['Relevance']:.1f}")
    c4.metric("Coverage Avg", f"{avgs['Concept Coverage']:.1f}")

    viz_col1, viz_col2 = st.columns(2)
    with viz_col1:
        st.plotly_chart(
            build_rubric_radar_chart(avgs, title="Session Rubric Profile"),
            use_container_width=True,
        )
    with viz_col2:
        if report["items"]:
            q_df = pd.DataFrame(
                {
                    "Question": [f"Q{i}" for i in range(1, len(report["items"]) + 1)],
                    "Score": [item["total_score"] for item in report["items"]],
                }
            )
            fig_q = px.bar(
                q_df,
                x="Question",
                y="Score",
                text_auto=".1f",
                title="Question-by-Question Scores",
            )
            fig_q.update_traces(marker_color="#06B6D4")
            fig_q.update_layout(
                title=dict(font=dict(color="#F8FAFC", size=15)),
                yaxis=dict(range=[0, 105], gridcolor="rgba(148,163,184,0.16)", color="#CBD5E1"),
                xaxis=dict(color="#CBD5E1"),
                height=340,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_q, use_container_width=True)

    st.subheader("Question-by-Question Review")
    for idx, item in enumerate(report["items"], start=1):
        with st.expander(f"Q{idx}: {item['question_text']} — Score: {item['total_score']:.1f}/100"):
            st.markdown(f"**Your Answer:** {item['answer_text']}")
            st.markdown(
                f"**Scores:** Relevance {item['relevance_score']:.1f} | "
                f"Coverage {item['coverage_score']:.1f} | "
                f"Completeness {item['completeness_score']:.1f} | "
                f"Clarity {item['clarity_score']:.1f}"
            )
            st.markdown(f"**Covered Concepts:** {', '.join(item['covered_concepts']) or 'None'}")
            st.markdown(f"**Concepts to Revisit:** {', '.join(item['missing_concepts']) or 'None'}")
            st.markdown(f"**Tip:** {item['feedback'].get('improvement_tip', '')}")
            st.markdown(f"**Reference Outline:** {item['reference_outline']}")

    if report.get("proctor_events"):
        with st.expander("Proctoring & Integrity Audit Log"):
            st.dataframe(pd.DataFrame(report["proctor_events"]), use_container_width=True, hide_index=True)

    if report.get("assistant_messages"):
        with st.expander("AI Assistant Dialogue History"):
            st.dataframe(pd.DataFrame(report["assistant_messages"]), use_container_width=True, hide_index=True)

    md_text = render_report_markdown(report)
    html_text = render_report_html(report)
    col_dl1, col_dl2, col_dl3 = st.columns(3)
    with col_dl1:
        st.download_button(
            "Download Markdown Report",
            data=md_text,
            file_name=f"session_{target_sid}_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with col_dl2:
        st.download_button(
            "Download Printable HTML Report",
            data=html_text,
            file_name=f"session_{target_sid}_report.html",
            mime="text/html",
            use_container_width=True,
        )
    with col_dl3:
        if st.button("Save Report to reports/ Folder", use_container_width=True):
            saved_path = save_report_markdown(report, REPORTS_DIR)
            st.success(f"Saved to `{saved_path.name}`.")

    if st.button("Practice Another Session", type="primary"):
        navigate_to("Interview Setup")
        st.rerun()


def render_history(db: DatabaseManager) -> None:
    """Performance Analytics & History page with donut gauge, insights, and session controls."""
    st.header("Performance Analytics & Practice History")
    user_id = st.session_state.user["user_id"]
    df = get_user_sessions_dataframe(db, user_id)

    if df.empty:
        st.info("No completed practice sessions found for your account.")
        if st.button("Load Sample Demo History (3 Sessions)"):
            created = seed_demo_practice_history(db, user_id)
            st.success(f"Created {created} evaluated sample sessions.")
            st.rerun()
        return

    summary = compute_user_performance_summary(db, user_id)
    a_col1, a_col2 = st.columns([1.35, 1.0], gap="medium")
    with a_col1:
        fig = px.area(
            df,
            x="session_label",
            y="overall_score",
            color="role",
            markers=True,
            title="Score Progression by Role",
            labels={"session_label": "Session", "overall_score": "Overall Score"},
        )
        fig.update_layout(
            title=dict(font=dict(color="#F0FDFA", size=15)),
            yaxis=dict(range=[0, 105], gridcolor="rgba(34,211,238,0.16)", color="#BAE6FD"),
            xaxis=dict(color="#BAE6FD"),
            paper_bgcolor="rgba(6, 24, 44, 0.76)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=320,
        )
        st.plotly_chart(fig, use_container_width=True)

    with a_col2:
        st.plotly_chart(build_donut_gauge(summary["average_score"], "Avg Score"), use_container_width=True)
        delta_val = round(float(summary["latest_score"]) - float(df["overall_score"].iloc[0]), 1)
        trend_txt = f"↑ +{delta_val:.1f} pts vs first session" if delta_val >= 0 else f"{delta_val:.1f} pts vs first session"
        st.markdown(
            compact_html(f"""
            <div class="sia-glass-card">
                <div class="sia-card-title"><span>✨ Key Insights</span></div>
                <div style="font-size:0.86rem;color:#86EFAC;font-weight:600;margin-bottom:5px;">{html.escape(trend_txt)}</div>
                <div style="font-size:0.86rem;color:#E2E8F0;margin-bottom:4px;">📅 {summary['total_sessions']} interview(s) completed</div>
                <div style="font-size:0.86rem;color:#C4B5FD;">🏆 Best score: {summary['best_score']:.1f} / 100</div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    render_motivational_banner("Keep it up! You are improving consistently across practice sessions.")

    cols = ["session_id", "role", "difficulty", "question_count", "overall_score"]
    if "status" in df.columns:
        cols.append("status")
    cols.append("completed_at")

    display_df = df[cols].rename(
        columns={
            "session_id": "Session ID",
            "role": "Role",
            "difficulty": "Difficulty",
            "question_count": "Questions",
            "overall_score": "Score (/100)",
            "status": "Status",
            "completed_at": "Completed At (UTC)",
        }
    )
    st.dataframe(display_df.iloc[::-1], use_container_width=True, hide_index=True)

    st.subheader("Inspect or Manage Sessions")
    session_ids = list(df["session_id"].iloc[::-1])
    selected_sid = st.selectbox("Select Session ID", session_ids)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Open Selected Report", use_container_width=True):
            st.session_state.last_report_session_id = int(selected_sid)
            navigate_to("Session Report")
            st.rerun()
    with col2:
        if st.button("Delete Selected Session", use_container_width=True):
            if db.delete_session(int(selected_sid), user_id):
                if st.session_state.last_report_session_id == int(selected_sid):
                    st.session_state.last_report_session_id = None
                st.success(f"Deleted Session #{selected_sid}.")
                st.rerun()

    st.divider()
    with st.expander("Delete All Practice History"):
        st.warning("This permanently deletes all your saved interview sessions, answers, and evaluations.")
        confirm_delete = st.checkbox("Yes, I want to permanently delete all my practice history.")
        if st.button("Delete All History", disabled=not confirm_delete):
            removed = db.delete_user_history(user_id)
            st.session_state.last_report_session_id = None
            st.success(f"Removed {removed} session(s) from your history.")
            st.rerun()


def render_question_bank_manager(db: DatabaseManager) -> None:
    """Dynamic SQLite Question Bank CRUD page."""
    st.header("Dynamic Question Bank")
    st.write("Browse, add, or remove interview questions stored dynamically in SQLite.")

    f1, f2 = st.columns(2)
    with f1:
        filter_role = st.selectbox("Filter by Role", ["All"] + ROLES)
    with f2:
        filter_diff = st.selectbox("Filter by Difficulty", ["All"] + DIFFICULTIES)

    questions = db.get_questions(
        role=None if filter_role == "All" else filter_role,
        difficulty=None if filter_diff == "All" else filter_diff,
    )
    st.caption(f"Showing **{len(questions)}** question(s) in database.")

    if questions:
        q_table = pd.DataFrame(
            [
                {
                    "ID": q["question_id"],
                    "Role": q["role"],
                    "Category": q["category"],
                    "Difficulty": q["difficulty"],
                    "Question": q["question_text"],
                    "Custom/AI": "Yes" if q["is_generated"] else "Starter",
                }
                for q in questions
            ]
        )
        st.dataframe(q_table, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Add New Question to SQLite")
    with st.form("add_question_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            q_role = st.selectbox("Role", ROLES)
        with c2:
            q_cat = st.selectbox("Category", ["Technical", "Behavioural"])
        with c3:
            q_diff = st.selectbox("Difficulty", DIFFICULTIES)
        q_text = st.text_input("Question Text", placeholder="e.g., What are Python dataclasses and when should you use them?")
        q_concepts = st.text_input(
            "Expected Concepts (comma-separated)",
            placeholder="e.g., boilerplate reduction, type annotations, frozen immutability, default_factory",
        )
        q_outline = st.text_area(
            "Reference Answer Outline",
            placeholder="Write a 2-4 sentence model outline used by the NLP rubric evaluator...",
        )
        add_submitted = st.form_submit_button("Save Question to Database", type="primary")

    if add_submitted:
        concepts_list = [c.strip() for c in q_concepts.split(",") if c.strip()]
        if not q_text.strip() or not concepts_list or not q_outline.strip():
            st.error("Please fill in question text, at least one expected concept, and a reference outline.")
        else:
            qid = db.upsert_question(
                role=q_role,
                category=q_cat,
                difficulty=q_diff,
                question_text=q_text,
                expected_concepts=concepts_list,
                reference_outline=q_outline,
                is_generated=True,
            )
            st.success(f"Saved Question #{qid} dynamically into SQLite!")
            st.rerun()

    custom_qs = [q for q in questions if q["is_generated"]]
    if custom_qs:
        del_id = st.selectbox(
            "Delete Custom/AI Question by ID",
            [q["question_id"] for q in custom_qs],
        )
        if st.button("Delete Selected Custom Question"):
            if db.delete_question(int(del_id)):
                st.success(f"Deleted Question #{del_id}.")
                st.rerun()


def render_resume_analysis(db: DatabaseManager) -> None:
    """Resume Analyzer page persisting extracted skills per user in SQLite."""
    st.header("💼 Resume Analyzer")
    st.write(
        "Upload a PDF, DOCX, or TXT resume (up to 5 MB) to extract technical and workplace skills "
        "and tailor practice questions. Raw files are parsed in memory; extracted skill tags are saved in SQLite."
    )
    st.caption("Note: Skill extraction suggests practice topics only and never evaluates job suitability.")

    user_id = st.session_state.user["user_id"]
    col_up, col_res = st.columns([1.0, 1.15], gap="large")

    with col_up:
        render_resume_upload_hero()
        uploaded = st.file_uploader("Upload Resume", type=["pdf", "docx", "txt"])
        if uploaded is not None:
            try:
                extracted_text = extract_text_from_resume(uploaded.name, uploaded.getvalue())
                analysis = analyze_resume_text(extracted_text)
                db.save_resume_profile(
                    user_id=user_id,
                    filename=uploaded.name,
                    detected_skills=analysis["detected_skills"],
                    recommended_roles=analysis["recommended_roles"],
                    recommended_topics=analysis["recommended_topics"],
                )
                st.session_state.resume_analysis = analysis
                st.success(f"Extracted and saved {len(analysis['detected_skills'])} skill(s) from `{uploaded.name}`.")
            except ValueError as exc:
                st.error(str(exc))

        manual_skills = st.text_input(
            "Or enter skills manually (comma-separated)",
            placeholder="e.g., Python, SQL, Pandas, React, Communication",
        )
        if st.button("Analyze Manual Skills", use_container_width=True):
            if not manual_skills.strip():
                st.error("Please enter at least one skill.")
            else:
                analysis = analyze_resume_text(manual_skills)
                db.save_resume_profile(
                    user_id=user_id,
                    filename="manual_entry",
                    detected_skills=analysis["detected_skills"],
                    recommended_roles=analysis["recommended_roles"],
                    recommended_topics=analysis["recommended_topics"],
                )
                st.session_state.resume_analysis = analysis
                st.success("Saved manual skill profile to SQLite.")

    with col_res:
        analysis = st.session_state.resume_analysis
        if analysis:
            sk_cnt = len(analysis["detected_skills"])
            st.markdown(
                compact_html(f"""
                <div class="sia-glass-card">
                    <div class="sia-card-title"><span>Analysis Results</span></div>
                    <div style="display:flex;align-items:center;gap:0.85rem;margin-bottom:0.85rem;">
                        <div class="sia-activity-icon sia-act-green">✔</div>
                        <div>
                            <div style="font-size:0.84rem;color:#94A3B8;font-weight:600;">Skills Matched</div>
                            <div style="font-size:1.35rem;font-weight:800;color:#FFFFFF;">{sk_cnt} Skills Detected</div>
                        </div>
                    </div>
                </div>
                """),
                unsafe_allow_html=True,
            )
            st.subheader("Detected Skills")
            if analysis["detected_skills"]:
                pills = [(s, "sia-pill-blue") for s in analysis["detected_skills"]]
                st.markdown(render_pills(pills), unsafe_allow_html=True)
            else:
                st.warning("No skills from the built-in dictionary matched; try adding manual skills on the left.")

            if analysis.get("recommended_roles") and analysis.get("skills_by_role"):
                role_match_df = pd.DataFrame(
                    [
                        {
                            "Role": r,
                            "Matched Skills": len(analysis["skills_by_role"].get(r, [])),
                        }
                        for r in analysis["recommended_roles"]
                    ]
                )
                fig_roles = px.bar(
                    role_match_df,
                    x="Matched Skills",
                    y="Role",
                    orientation="h",
                    title="Skill Alignment by Practice Role",
                    text_auto=True,
                )
                fig_roles.update_traces(marker_color="#06B6D4")
                fig_roles.update_layout(
                    yaxis=dict(autorange="reversed", color="#CBD5E1"),
                    xaxis=dict(color="#CBD5E1"),
                    title=dict(font=dict(color="#F8FAFC", size=14)),
                    height=240,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig_roles, use_container_width=True)

            st.subheader("Recommended Practice Topics")
            for topic in analysis["recommended_topics"]:
                st.markdown(f"- 💡 {topic}")

            if st.button("Use These Skills in Interview Setup", type="primary", use_container_width=True):
                st.session_state.focus_skills = analysis["detected_skills"]
                if analysis["recommended_roles"]:
                    st.session_state.preferred_role = analysis["recommended_roles"][0]
                navigate_to("Interview Setup")
                st.rerun()
        else:
            st.markdown(
                compact_html("""
                <div class="sia-glass-card">
                    <div class="sia-card-title"><span>Analysis Results</span></div>
                    <p style="color:#94A3B8;font-size:0.9rem;margin:0;">
                        Upload your resume or enter skills on the left to see matched skills, role alignment,
                        and personalized interview topic suggestions here.
                    </p>
                </div>
                """),
                unsafe_allow_html=True,
            )


def main() -> None:
    st.set_page_config(
        page_title="Smart Interview Practice Assistant",
        page_icon="🎯",
        layout="wide",
    )
    inject_custom_theme()
    db = get_seeded_database(
        os.getenv("SMART_INTERVIEW_DB_PATH", ""),
        os.getenv("SMART_INTERVIEW_USERS_FILE", ""),
    )
    init_session_state(db)
    render_sidebar(db)

    page = st.session_state.page
    user = st.session_state.user
    render_topbar(
        page_name=page,
        username=user["username"] if user else None,
        is_guest=bool(user.get("is_guest")) if user else True,
        proctor_active=bool(st.session_state.active_session_id and st.session_state.proctor_verified and st.session_state.proctor_required),
    )

    protected_pages = {
        "Interview Setup",
        "Interview Room",
        "Session Report",
        "History",
        "Question Bank",
        "Resume Analysis",
    }

    if page == "Home / Dashboard":
        render_home_dashboard(db)
    elif page == "Login / Register":
        render_login_register(db, redirect_page="Home / Dashboard")
    elif page in protected_pages and not user:
        st.warning(f"Please **Log In** or **Sign Up** to access **{page}**.")
        render_login_register(db, redirect_page=page)
    elif page == "Interview Setup":
        render_interview_setup(db)
    elif page == "Interview Room":
        render_interview_room(db)
    elif page == "Session Report":
        render_session_report(db)
    elif page == "History":
        render_history(db)
    elif page == "Question Bank":
        render_question_bank_manager(db)
    elif page == "Resume Analysis":
        render_resume_analysis(db)


if __name__ == "__main__":
    main()
