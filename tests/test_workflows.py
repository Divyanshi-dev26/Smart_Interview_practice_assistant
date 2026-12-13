"""Integration tests covering authentication, interview workflow, resume parsing, and fallback."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from docx import Document

from database.db import DatabaseManager
from modules.ai_interviewer import generate_assistant_hint, generate_followup_prompt
from modules.authentication import authenticate_user, get_or_create_guest_user, register_user
from modules.interview_engine import InterviewSessionEngine
from modules.performance import compute_user_performance_summary, seed_demo_practice_history
from modules.question_bank import ensure_question_bank_seeded
from modules.question_generator import generate_role_questions
from modules.report_generator import (
    build_session_report,
    render_report_html,
    render_report_markdown,
)
from modules.resume_analyzer import analyze_resume_text, extract_text_from_resume


def test_authentication_failures_do_not_leak_detail(monkeypatch, tmp_path: Path) -> None:
    """TC-11: Wrong password and unknown user return the exact same generic failure message."""
    users_file = tmp_path / "users_store.json"
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(users_file))
    db = DatabaseManager(tmp_path / "app.db")
    ok, _, _ = register_user(db, "student1", "student1@college.edu", "Password123")
    assert ok
    assert users_file.exists()

    # Even with a brand new SQLite DB, user can log in directly without signing up again
    db2 = DatabaseManager(tmp_path / "fresh_app.db")
    ok_direct, _, user_direct = authenticate_user(db2, "student1", "Password123")
    assert ok_direct and user_direct is not None

    ok_bad_pw, msg_bad_pw, _ = authenticate_user(db, "student1", "WrongPassword")
    ok_bad_user, msg_bad_user, _ = authenticate_user(db, "nobody", "WrongPassword")
    assert not ok_bad_pw and not ok_bad_user
    assert msg_bad_pw == msg_bad_user


def test_end_to_end_interview_session_and_report(tmp_path: Path) -> None:
    """TC-02, TC-03, TC-07, TC-08: Full mock interview setup, submission, completion, and report."""
    db = DatabaseManager(tmp_path / "app.db")
    ensure_question_bank_seeded(db)
    guest = get_or_create_guest_user(db)
    engine = InterviewSessionEngine(db)

    session_id, questions, _ = engine.start_session(
        user_id=guest["user_id"],
        role="Web Developer",
        difficulty="Beginner",
        question_count=3,
    )
    assert len(questions) == 3

    for q in questions:
        eval_res = engine.submit_answer(
            session_id=session_id,
            question=q,
            answer_text=(
                f"In web development, {q['reference_outline']} "
                "For example, applying this carefully improves reliability and accessibility."
            ),
        )
        assert eval_res["total_score"] > 50.0

    overall = engine.finalize_session(session_id)
    assert overall > 50.0

    report = build_session_report(db, session_id)
    assert report["questions_completed"] == 3
    md = render_report_markdown(report)
    assert "Smart Interview Practice Assistant" in md
    assert "Web Developer" in md

    html_out = render_report_html(report)
    assert "<!DOCTYPE html>" in html_out
    assert "Web Developer" in html_out

    summary = compute_user_performance_summary(db, guest["user_id"])
    assert summary["total_sessions"] == 1
    assert summary["total_questions_answered"] == 3


def test_demo_history_seeding(tmp_path: Path) -> None:
    """Demo history helper creates 3 real evaluated sessions for viva demonstrations."""
    db = DatabaseManager(tmp_path / "demo.db")
    ensure_question_bank_seeded(db)
    guest = get_or_create_guest_user(db)
    created = seed_demo_practice_history(db, guest["user_id"])
    assert created == 3
    summary = compute_user_performance_summary(db, guest["user_id"])
    assert summary["total_sessions"] == 3
    assert summary["total_questions_answered"] == 9


def test_resume_validation_and_docx_extraction() -> None:
    """TC-09: Unsupported extensions are rejected; valid DOCX resumes extract skills cleanly."""
    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_text_from_resume("malware.exe", b"MZ...")

    with pytest.raises(ValueError, match="Unsupported file format"):
        extract_text_from_resume("photo.png", b"\x89PNG\r\n")

    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Skills: Python, FastAPI, PostgreSQL, SQL, Pandas, Docker, Git, Unit Testing.")
    doc.save(buf)

    text = extract_text_from_resume("resume.docx", buf.getvalue())
    analysis = analyze_resume_text(text)
    assert "Python" in analysis["detected_skills"]
    assert "SQL" in analysis["detected_skills"] or "SQL / Databases" in analysis["detected_skills"]
    assert len(analysis["recommended_roles"]) >= 1
    assert len(analysis["recommended_topics"]) >= 1


def test_ai_unavailable_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """TC-10: Unavailable external AI service safely falls back to local question bank."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-invalid-test-key")

    import requests

    def failing_post(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise requests.RequestException("Simulated offline failure")

    monkeypatch.setattr(requests, "post", failing_post)

    generated, status = generate_role_questions(
        role="Python Developer",
        difficulty="Intermediate",
        count=2,
        allow_external_ai=True,
    )
    assert generated == []
    assert "fell back" in status.lower()

    db = DatabaseManager(tmp_path / "fallback.db")
    ensure_question_bank_seeded(db)
    guest = get_or_create_guest_user(db)
    engine = InterviewSessionEngine(db)
    session_id, questions, _ = engine.start_session(
        user_id=guest["user_id"],
        role="Python Developer",
        difficulty="Intermediate",
        question_count=3,
        use_ai_questions=True,
        allow_external_ai=True,
    )
    assert session_id > 0
    assert len(questions) == 3


def test_proctor_violation_stops_interview_and_logs_report(tmp_path: Path) -> None:
    """Turning off cam/mic/screen or splitting screen stops session and records audit event."""
    db = DatabaseManager(tmp_path / "proctor.db")
    ensure_question_bank_seeded(db)
    guest = get_or_create_guest_user(db)
    engine = InterviewSessionEngine(db)

    session_id, questions, _ = engine.start_session(
        user_id=guest["user_id"],
        role="Python Developer",
        difficulty="Beginner",
        question_count=3,
        proctor_enabled=True,
    )
    engine.log_proctor_ready(session_id)

    eval_res = engine.submit_answer(
        session_id=session_id,
        question=questions[0],
        answer_text=questions[0]["reference_outline"],
    )
    hint = generate_assistant_hint(questions[1])
    followup = generate_followup_prompt(questions[0], eval_res)
    assert "Coach Hint" in hint
    assert "AI Assistant Follow-up" in followup

    partial = engine.abort_for_violation(
        session_id=session_id,
        event_type="SCREEN_SHARE_OFF",
        reason="Screen sharing was stopped during the interview.",
    )
    assert partial > 0.0

    report = build_session_report(db, session_id)
    assert report["session"]["status"] == "STOPPED_VIOLATION"
    assert "Screen sharing was stopped" in report["session"]["termination_reason"]
    assert len(report["proctor_events"]) == 2
    assert "STOPPED_VIOLATION" in render_report_markdown(report)
