"""Unit tests for SQLite database layer and history management."""

from __future__ import annotations

from pathlib import Path

from database.db import DatabaseManager
from modules.authentication import authenticate_user, hash_password, register_user
from modules.question_bank import ensure_question_bank_seeded, select_questions


def test_schema_and_seeding(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "test.db")
    seeded = ensure_question_bank_seeded(db)
    assert seeded >= 75

    py_beginner = select_questions(db, role="Python Developer", difficulty="Beginner", count=5)
    assert len(py_beginner) == 5
    assert all(q["role"] == "Python Developer" for q in py_beginner)
    assert all(q["difficulty"] == "Beginner" for q in py_beginner)


def test_user_registration_and_parameterized_safety(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(tmp_path / "users.json"))
    db = DatabaseManager(tmp_path / "test.db")
    ok, msg, user = register_user(db, "alice_dev", "alice@example.com", "secret123")
    assert ok and user is not None
    assert user["password_hash"] != "secret123"

    # Attempt SQL injection string in login identifier
    ok_inj, err_inj, user_inj = authenticate_user(db, "' OR '1'='1", "anything")
    assert not ok_inj
    assert user_inj is None
    assert "password" in err_inj.lower() and "incorrect" not in err_inj.lower()


def test_session_history_and_delete(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "test.db")
    ensure_question_bank_seeded(db)
    uid = db.create_user("bob_user", "bob@example.com", hash_password("pass1234"))
    questions = select_questions(db, role="Data Analyst", difficulty="Beginner", count=2)

    session_id = db.create_session(uid, role="Data Analyst", difficulty="Beginner", question_count=2)
    db.save_answer_and_evaluation(
        session_id=session_id,
        question_id=questions[0]["question_id"],
        answer_text="INNER JOIN returns matching rows from both tables while LEFT JOIN keeps all left rows.",
        evaluation={
            "relevance_score": 82.0,
            "coverage_score": 75.0,
            "completeness_score": 70.0,
            "clarity_score": 78.0,
            "total_score": 76.7,
            "covered_concepts": ["INNER JOIN", "LEFT JOIN"],
            "missing_concepts": ["FULL OUTER JOIN"],
            "strengths": ["Clear distinction."],
            "improvement_tip": "Also mention FULL OUTER JOIN.",
            "summary": "Good start.",
        },
    )
    db.complete_session(session_id, 76.7)

    sessions = db.get_user_sessions(uid, completed_only=True)
    assert len(sessions) == 1
    assert sessions[0]["overall_score"] == 76.7

    details = db.get_session_details(session_id)
    assert len(details) == 1
    assert details[0]["covered_concepts"] == ["INNER JOIN", "LEFT JOIN"]

    # TC-12: Delete practice history cascades answers & evaluations
    deleted_count = db.delete_user_history(uid)
    assert deleted_count == 1
    assert db.get_user_sessions(uid) == []
    assert db.get_session_details(session_id) == []


def test_dynamic_resume_proctor_and_question_crud(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "dynamic.db")
    uid = db.create_user("dyn_user", "dyn@example.com", hash_password("pass1234"))

    # Dynamic question CRUD
    qid = db.upsert_question(
        role="Python Developer",
        category="Technical",
        difficulty="Intermediate",
        question_text="What is a Python dataclass?",
        expected_concepts=["boilerplate", "type hints", "frozen"],
        reference_outline="Dataclasses reduce boilerplate for classes storing data with type hints.",
        is_generated=True,
    )
    assert db.get_question_by_id(qid) is not None
    assert db.delete_question(qid)
    assert db.get_question_by_id(qid) is None

    # Dynamic resume profile persistence
    db.save_resume_profile(
        user_id=uid,
        filename="cv.pdf",
        detected_skills=["Python", "SQL"],
        recommended_roles=["Python Developer"],
        recommended_topics=["OOP"],
    )
    latest = db.get_latest_resume_profile(uid)
    assert latest is not None
    assert latest["detected_skills"] == ["Python", "SQL"]

    # Proctor event & assistant dialogue persistence
    sid = db.create_session(uid, role="Python Developer", difficulty="Beginner", proctor_enabled=True)
    db.log_proctor_event(sid, "PROCTOR_READY", "All streams active")
    db.save_assistant_message(sid, "ai_interviewer", "Welcome to your interview.")
    db.stop_session_for_violation(sid, "Split-screen detected", partial_score=0.0)

    sess = db.get_session(sid)
    assert sess is not None and sess["status"] == "STOPPED_VIOLATION"
    assert sess["termination_reason"] == "Split-screen detected"
    assert len(db.get_proctor_events(sid)) == 1
    assert len(db.get_session_assistant_messages(sid)) == 1
