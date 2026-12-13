"""Mock interview session lifecycle engine."""

from __future__ import annotations

from typing import Any

from database.db import DatabaseManager
from modules.answer_evaluator import RubricWeights, evaluate_answer
from modules.question_bank import select_questions
from modules.question_generator import generate_ai_feedback_note, generate_role_questions


class InterviewSessionEngine:
    """Coordinates interview setup, answer submission, evaluation, and completion."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def start_session(
        self,
        user_id: int,
        role: str,
        difficulty: str,
        experience_level: str = "Entry-Level (0-2 yrs)",
        question_count: int = 5,
        focus_topics: list[str] | None = None,
        use_ai_questions: bool = False,
        allow_external_ai: bool = False,
        proctor_enabled: bool = False,
    ) -> tuple[int, list[dict[str, Any]], str]:
        """Create a new interview session and return (session_id, questions, status_note)."""
        status_note = "Questions selected from local question bank."
        selected: list[dict[str, Any]] = []

        if use_ai_questions:
            ai_count = min(2, question_count)
            generated, gen_status = generate_role_questions(
                role=role,
                difficulty=difficulty,
                count=ai_count,
                skills=focus_topics,
                allow_external_ai=allow_external_ai,
            )
            status_note = gen_status
            for item in generated:
                q_id = self.db.upsert_question(
                    role=item["role"],
                    category=item["category"],
                    difficulty=item["difficulty"],
                    question_text=item["question_text"],
                    expected_concepts=item["expected_concepts"],
                    reference_outline=item["reference_outline"],
                    is_generated=True,
                )
                stored = self.db.get_question_by_id(q_id)
                if stored:
                    selected.append(stored)

        remaining = question_count - len(selected)
        if remaining > 0:
            local_questions = select_questions(
                db=self.db,
                role=role,
                difficulty=difficulty,
                count=question_count,
                focus_topics=focus_topics,
            )
            existing_ids = {q["question_id"] for q in selected}
            for q in local_questions:
                if q["question_id"] not in existing_ids:
                    selected.append(q)
                    existing_ids.add(q["question_id"])
                if len(selected) >= question_count:
                    break

        session_id = self.db.create_session(
            user_id=user_id,
            role=role,
            difficulty=difficulty,
            experience_level=experience_level,
            question_count=len(selected),
            proctor_enabled=proctor_enabled,
        )
        return session_id, selected, status_note

    def submit_answer(
        self,
        session_id: int,
        question: dict[str, Any],
        answer_text: str,
        input_mode: str = "text",
        weights: RubricWeights | None = None,
        allow_external_ai: bool = False,
    ) -> dict[str, Any]:
        """Validate, evaluate, and persist an answer for the current session."""
        evaluation = evaluate_answer(
            answer_text=answer_text,
            question=question,
            weights=weights,
        )

        if allow_external_ai:
            ai_note = generate_ai_feedback_note(
                question_text=question["question_text"],
                answer_text=answer_text,
                missing_concepts=evaluation["missing_concepts"],
                allow_external_ai=True,
            )
            if ai_note:
                evaluation["ai_feedback"] = ai_note

        answer_id, evaluation_id = self.db.save_answer_and_evaluation(
            session_id=session_id,
            question_id=question["question_id"],
            answer_text=answer_text,
            evaluation=evaluation,
            input_mode=input_mode,
        )
        evaluation["answer_id"] = answer_id
        evaluation["evaluation_id"] = evaluation_id
        return evaluation

    def finalize_session(self, session_id: int) -> float:
        """Calculate overall session score from saved evaluations and mark completed."""
        details = self.db.get_session_details(session_id)
        if not details:
            overall = 0.0
        else:
            overall = round(
                sum(float(item["total_score"]) for item in details) / len(details),
                2,
            )
        self.db.complete_session(session_id=session_id, overall_score=overall)
        return overall

    def log_proctor_ready(self, session_id: int) -> None:
        """Record that Camera, Mic, and Screen Share were verified active."""
        self.db.log_proctor_event(
            session_id=session_id,
            event_type="PROCTOR_READY",
            details="Camera, Microphone, and Screen Share verified active.",
        )

    def abort_for_violation(
        self,
        session_id: int,
        event_type: str,
        reason: str,
    ) -> float:
        """Stop an active interview session immediately on integrity violation."""
        self.db.log_proctor_event(session_id=session_id, event_type=event_type, details=reason)
        details = self.db.get_session_details(session_id)
        partial_score = (
            round(sum(float(item["total_score"]) for item in details) / len(details), 2)
            if details
            else 0.0
        )
        self.db.stop_session_for_violation(
            session_id=session_id,
            reason=reason,
            partial_score=partial_score,
        )
        return partial_score
