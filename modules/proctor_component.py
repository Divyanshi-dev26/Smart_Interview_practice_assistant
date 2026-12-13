"""Streamlit custom component wrapper for live AI Interviewer & Proctoring."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit.components.v1 as components

COMPONENT_DIR = Path(__file__).resolve().parent.parent / "components" / "proctor_assistant"

_proctor_component = components.declare_component(
    "proctor_assistant",
    path=str(COMPONENT_DIR),
)


def render_proctor_assistant(
    session_id: int,
    question_index: int,
    question_text: str,
    ai_prompt: str,
    proctor_required: bool,
    session_active: bool,
    proctor_verified: bool = False,
    seconds_remaining: int = 180,
    key: str = "proctor_assistant_widget",
) -> dict[str, Any] | None:
    """Render the live Camera/Mic/Screen-Share Proctor & AI Voice Assistant component."""
    return _proctor_component(
        session_id=int(session_id),
        question_index=int(question_index),
        question_text=question_text,
        ai_prompt=ai_prompt,
        proctor_required=bool(proctor_required),
        session_active=bool(session_active),
        proctor_verified=bool(proctor_verified),
        seconds_remaining=int(seconds_remaining),
        key=key,
        default=None,
    )
