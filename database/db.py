"""SQLite database access layer using parameterized queries and dynamic persistence."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
DEFAULT_DB_PATH = Path(
    os.getenv("SMART_INTERVIEW_DB_PATH", str(PROJECT_ROOT / "database" / "smart_interview.db"))
)


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class DatabaseManager:
    """Manages SQLite connections, schema initialization, migrations, and CRUD operations."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        resolved = (
            db_path
            if db_path is not None
            else os.getenv("SMART_INTERVIEW_DB_PATH", str(DEFAULT_DB_PATH))
        )
        self.db_path = Path(resolved)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection with foreign keys enabled and dict-like rows."""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_schema(self) -> None:
        """Create database tables, indexes, and apply safe additive column migrations."""
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self.connect() as conn:
            conn.executescript(schema_sql)
            existing_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(interview_sessions)").fetchall()
            }
            if "status" not in existing_cols:
                conn.execute(
                    "ALTER TABLE interview_sessions ADD COLUMN status TEXT NOT NULL DEFAULT 'IN_PROGRESS'"
                )
            if "termination_reason" not in existing_cols:
                conn.execute("ALTER TABLE interview_sessions ADD COLUMN termination_reason TEXT")
            if "proctor_enabled" not in existing_cols:
                conn.execute(
                    "ALTER TABLE interview_sessions ADD COLUMN proctor_enabled INTEGER NOT NULL DEFAULT 0"
                )

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------
    def create_user(
        self,
        username: str,
        email: str,
        password_hash: str,
        is_guest: bool = False,
    ) -> int:
        """Insert a new user and return user_id."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (username, email, password_hash, is_guest, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username.strip(), email.strip().lower(), password_hash, int(is_guest), utc_now_iso()),
            )
            return int(cursor.lastrowid)

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        """Fetch a user record by username (case-insensitive)."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(username) = LOWER(?)",
                (username.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        """Fetch a user record by email (case-insensitive)."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
                (email.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        """Fetch a user record by user_id."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    # ------------------------------------------------------------------
    # Questions (Dynamic Bank + Custom CRUD)
    # ------------------------------------------------------------------
    def upsert_question(
        self,
        role: str,
        category: str,
        difficulty: str,
        question_text: str,
        expected_concepts: list[Any],
        reference_outline: str,
        is_generated: bool = False,
    ) -> int:
        """Insert a question or update its rubric if it already exists; return question_id."""
        concepts_json = json.dumps(expected_concepts, ensure_ascii=False)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO questions (
                    role, category, difficulty, question_text,
                    expected_concepts, reference_outline, is_generated
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(role, difficulty, question_text) DO UPDATE SET
                    category = excluded.category,
                    expected_concepts = excluded.expected_concepts,
                    reference_outline = excluded.reference_outline
                """,
                (
                    role.strip(),
                    category.strip(),
                    difficulty.strip(),
                    question_text.strip(),
                    concepts_json,
                    reference_outline.strip(),
                    int(is_generated),
                ),
            )
            row = conn.execute(
                """
                SELECT question_id FROM questions
                WHERE role = ? AND difficulty = ? AND question_text = ?
                """,
                (role.strip(), difficulty.strip(), question_text.strip()),
            ).fetchone()
            return int(row["question_id"])

    def seed_questions(self, questions: list[dict[str, Any]]) -> int:
        """Seed a list of question dicts into the database and return count processed."""
        count = 0
        for item in questions:
            self.upsert_question(
                role=item["role"],
                category=item.get("category", "Technical"),
                difficulty=item["difficulty"],
                question_text=item["question_text"],
                expected_concepts=item.get("expected_concepts", []),
                reference_outline=item.get("reference_outline", ""),
                is_generated=bool(item.get("is_generated", False)),
            )
            count += 1
        return count

    def get_questions(
        self,
        role: str | None = None,
        difficulty: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query questions filtered optionally by role and difficulty."""
        clauses: list[str] = []
        params: list[Any] = []
        if role:
            clauses.append("role = ?")
            params.append(role)
        if difficulty:
            clauses.append("difficulty = ?")
            params.append(difficulty)

        query = "SELECT * FROM questions"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY question_id ASC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(int(limit))

        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._deserialize_question(dict(row)) for row in rows]

    def get_question_by_id(self, question_id: int) -> dict[str, Any] | None:
        """Fetch a single question by ID."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM questions WHERE question_id = ?",
                (question_id,),
            ).fetchone()
            return self._deserialize_question(dict(row)) if row else None

    def delete_question(self, question_id: int) -> bool:
        """Delete a question from the dynamic question bank."""
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM questions WHERE question_id = ?",
                (question_id,),
            )
            return cursor.rowcount > 0

    @staticmethod
    def _deserialize_question(row: dict[str, Any]) -> dict[str, Any]:
        row["expected_concepts"] = json.loads(row["expected_concepts"])
        row["is_generated"] = bool(row["is_generated"])
        return row

    # ------------------------------------------------------------------
    # Interview Sessions & Proctoring
    # ------------------------------------------------------------------
    def create_session(
        self,
        user_id: int,
        role: str,
        difficulty: str,
        experience_level: str = "Entry-Level",
        question_count: int = 5,
        proctor_enabled: bool = False,
    ) -> int:
        """Create an interview session and return session_id."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO interview_sessions (
                    user_id, role, experience_level, difficulty, question_count,
                    status, proctor_enabled, started_at
                )
                VALUES (?, ?, ?, ?, ?, 'IN_PROGRESS', ?, ?)
                """,
                (
                    user_id,
                    role,
                    experience_level,
                    difficulty,
                    int(question_count),
                    int(proctor_enabled),
                    utc_now_iso(),
                ),
            )
            return int(cursor.lastrowid)

    def complete_session(self, session_id: int, overall_score: float) -> None:
        """Mark a session completed and store its overall score."""
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE interview_sessions
                SET status = 'COMPLETED', completed_at = ?, overall_score = ?
                WHERE session_id = ?
                """,
                (utc_now_iso(), round(float(overall_score), 2), session_id),
            )

    def stop_session_for_violation(
        self,
        session_id: int,
        reason: str,
        partial_score: float = 0.0,
    ) -> None:
        """Terminate an interview session immediately on a proctoring integrity violation."""
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE interview_sessions
                SET status = 'STOPPED_VIOLATION',
                    termination_reason = ?,
                    completed_at = ?,
                    overall_score = ?
                WHERE session_id = ?
                """,
                (reason.strip(), utc_now_iso(), round(float(partial_score), 2), session_id),
            )

    def log_proctor_event(
        self,
        session_id: int,
        event_type: str,
        details: str,
    ) -> int:
        """Persist a proctoring / device-status event for auditability."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO proctor_events (session_id, event_type, details, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, event_type.strip(), details.strip(), utc_now_iso()),
            )
            return int(cursor.lastrowid)

    def get_proctor_events(self, session_id: int) -> list[dict[str, Any]]:
        """Fetch chronological proctor events for a session."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM proctor_events WHERE session_id = ? ORDER BY event_id ASC",
                (session_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_session(self, session_id: int) -> dict[str, Any] | None:
        """Fetch a single session by ID."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM interview_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_user_sessions(
        self,
        user_id: int,
        completed_only: bool = False,
    ) -> list[dict[str, Any]]:
        """Fetch all sessions for a user ordered newest first."""
        query = "SELECT * FROM interview_sessions WHERE user_id = ?"
        if completed_only:
            query += " AND completed_at IS NOT NULL"
        query += " ORDER BY started_at DESC, session_id DESC"

        with self.connect() as conn:
            rows = conn.execute(query, (user_id,)).fetchall()
            return [dict(row) for row in rows]

    def delete_session(self, session_id: int, user_id: int) -> bool:
        """Delete a single session belonging to user_id; return True if deleted."""
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM interview_sessions WHERE session_id = ? AND user_id = ?",
                (session_id, user_id),
            )
            return cursor.rowcount > 0

    def delete_user_history(self, user_id: int) -> int:
        """Delete all practice sessions (and cascaded answers/evaluations/events) for a user."""
        with self.connect() as conn:
            cursor = conn.execute(
                "DELETE FROM interview_sessions WHERE user_id = ?",
                (user_id,),
            )
            return int(cursor.rowcount)

    # ------------------------------------------------------------------
    # Resume Profiles & AI Assistant Interactions (Dynamic Storage)
    # ------------------------------------------------------------------
    def save_resume_profile(
        self,
        user_id: int,
        filename: str,
        detected_skills: list[str],
        recommended_roles: list[str],
        recommended_topics: list[str],
    ) -> int:
        """Persist extracted resume skill recommendations (never storing raw resume file)."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO resume_profiles (
                    user_id, filename, detected_skills, recommended_roles, recommended_topics, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    filename,
                    json.dumps(detected_skills, ensure_ascii=False),
                    json.dumps(recommended_roles, ensure_ascii=False),
                    json.dumps(recommended_topics, ensure_ascii=False),
                    utc_now_iso(),
                ),
            )
            return int(cursor.lastrowid)

    def get_latest_resume_profile(self, user_id: int) -> dict[str, Any] | None:
        """Return the latest saved resume skill profile for a user."""
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM resume_profiles
                WHERE user_id = ?
                ORDER BY profile_id DESC
                LIMIT 1
                """,
                (user_id,),
            ).fetchone()
            if not row:
                return None
            item = dict(row)
            item["detected_skills"] = json.loads(item["detected_skills"])
            item["recommended_roles"] = json.loads(item["recommended_roles"])
            item["recommended_topics"] = json.loads(item["recommended_topics"])
            return item

    def save_assistant_message(
        self,
        session_id: int,
        speaker: str,
        message: str,
        question_id: int | None = None,
    ) -> int:
        """Persist an AI interviewer or candidate dialogue entry."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO assistant_interactions (session_id, question_id, speaker, message, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, question_id, speaker.strip(), message.strip(), utc_now_iso()),
            )
            return int(cursor.lastrowid)

    def get_session_assistant_messages(self, session_id: int) -> list[dict[str, Any]]:
        """Retrieve AI interviewer dialogue entries for a session."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM assistant_interactions
                WHERE session_id = ?
                ORDER BY interaction_id ASC
                """,
                (session_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    # ------------------------------------------------------------------
    # Answers & Evaluations
    # ------------------------------------------------------------------
    def save_answer_and_evaluation(
        self,
        session_id: int,
        question_id: int,
        answer_text: str,
        evaluation: dict[str, Any],
        input_mode: str = "text",
    ) -> tuple[int, int]:
        """Persist an answer and its rubric evaluation atomically."""
        now = utc_now_iso()
        with self.connect() as conn:
            ans_cursor = conn.execute(
                """
                INSERT INTO answers (session_id, question_id, answer_text, input_mode, submitted_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, question_id, answer_text.strip(), input_mode, now),
            )
            answer_id = int(ans_cursor.lastrowid)

            feedback_payload = json.dumps(
                {
                    "strengths": evaluation.get("strengths", []),
                    "improvement_tip": evaluation.get("improvement_tip", ""),
                    "summary": evaluation.get("summary", ""),
                    "ai_feedback": evaluation.get("ai_feedback"),
                },
                ensure_ascii=False,
            )

            eval_cursor = conn.execute(
                """
                INSERT INTO evaluations (
                    answer_id, relevance_score, coverage_score, completeness_score,
                    clarity_score, total_score, covered_concepts, missing_concepts,
                    feedback, evaluated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    answer_id,
                    round(float(evaluation["relevance_score"]), 2),
                    round(float(evaluation["coverage_score"]), 2),
                    round(float(evaluation["completeness_score"]), 2),
                    round(float(evaluation["clarity_score"]), 2),
                    round(float(evaluation["total_score"]), 2),
                    json.dumps(evaluation.get("covered_concepts", []), ensure_ascii=False),
                    json.dumps(evaluation.get("missing_concepts", []), ensure_ascii=False),
                    feedback_payload,
                    now,
                ),
            )
            evaluation_id = int(eval_cursor.lastrowid)
            return answer_id, evaluation_id

    def get_session_details(self, session_id: int) -> list[dict[str, Any]]:
        """Fetch joined question, answer, and evaluation records for a session."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    a.answer_id,
                    a.session_id,
                    a.question_id,
                    a.answer_text,
                    a.input_mode,
                    a.submitted_at,
                    q.role,
                    q.category,
                    q.difficulty,
                    q.question_text,
                    q.expected_concepts,
                    q.reference_outline,
                    e.evaluation_id,
                    e.relevance_score,
                    e.coverage_score,
                    e.completeness_score,
                    e.clarity_score,
                    e.total_score,
                    e.covered_concepts,
                    e.missing_concepts,
                    e.feedback,
                    e.evaluated_at
                FROM answers a
                JOIN questions q ON a.question_id = q.question_id
                JOIN evaluations e ON a.answer_id = e.answer_id
                WHERE a.session_id = ?
                ORDER BY a.answer_id ASC
                """,
                (session_id,),
            ).fetchall()

            results: list[dict[str, Any]] = []
            for row in rows:
                item = dict(row)
                item["expected_concepts"] = json.loads(item["expected_concepts"])
                item["covered_concepts"] = json.loads(item["covered_concepts"])
                item["missing_concepts"] = json.loads(item["missing_concepts"])
                item["feedback"] = json.loads(item["feedback"])
                results.append(item)
            return results

    def get_user_answer_evaluations(self, user_id: int) -> list[dict[str, Any]]:
        """Fetch all evaluated answers across all completed sessions for a user."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    s.session_id,
                    s.role,
                    s.difficulty,
                    s.status,
                    s.started_at,
                    s.completed_at,
                    s.overall_score,
                    q.question_text,
                    q.category,
                    e.relevance_score,
                    e.coverage_score,
                    e.completeness_score,
                    e.clarity_score,
                    e.total_score,
                    e.covered_concepts,
                    e.missing_concepts
                FROM interview_sessions s
                JOIN answers a ON s.session_id = a.session_id
                JOIN questions q ON a.question_id = q.question_id
                JOIN evaluations e ON a.answer_id = e.answer_id
                WHERE s.user_id = ?
                ORDER BY s.started_at ASC, a.answer_id ASC
                """,
                (user_id,),
            ).fetchall()

            results: list[dict[str, Any]] = []
            for row in rows:
                item = dict(row)
                item["covered_concepts"] = json.loads(item["covered_concepts"])
                item["missing_concepts"] = json.loads(item["missing_concepts"])
                results.append(item)
            return results


def get_db_manager(db_path: str | Path | None = None) -> DatabaseManager:
    """Factory helper for creating or retrieving a DatabaseManager."""
    return DatabaseManager(db_path=db_path)
