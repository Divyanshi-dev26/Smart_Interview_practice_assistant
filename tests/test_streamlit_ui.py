"""Streamlit UI smoke and interaction tests using AppTest."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _signup_via_ui(at: AppTest, username: str = "demo_student", email: str = "demo@college.edu") -> None:
    """Helper to register an account inside the Login / Sign Up UI."""
    at.text_input[2].set_value(username)
    at.text_input[3].set_value(email)
    at.text_input[4].set_value("Secret123")
    at.text_input[5].set_value("Secret123")
    next(b for b in at.button if b.label == "Create Account").click().run()
    assert not at.exception


def test_app_home_loads_and_gates_protected_pages(monkeypatch, tmp_path: Path) -> None:
    """TC-01 & Auth Gate: Home loads cleanly; Interview Setup requires Login / Sign Up first."""
    monkeypatch.setenv("SMART_INTERVIEW_DB_PATH", str(tmp_path / "ui_test.db"))
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(tmp_path / "ui_users.json"))
    at = AppTest.from_file(APP_PATH, default_timeout=45)
    at.run()
    assert not at.exception
    assert any("Mock Interview" in h.value for h in at.header)

    # Clicking Interview Setup while logged out shows the Login / Sign Up gate
    next(b for b in at.button if "Interview Setup" in b.label).click().run()
    assert not at.exception
    assert any("Please **Log In** or **Sign Up**" in w.value for w in at.warning)


def test_ui_interview_setup_and_empty_validation(monkeypatch, tmp_path: Path) -> None:
    """TC-02 & TC-04 in UI: Sign up, configure practice setup, empty check, and evaluate."""
    monkeypatch.setenv("SMART_INTERVIEW_DB_PATH", str(tmp_path / "ui_flow.db"))
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(tmp_path / "ui_flow_users.json"))
    at = AppTest.from_file(APP_PATH, default_timeout=45)
    at.run()

    next(b for b in at.button if "Interview Setup" in b.label).click().run()
    _signup_via_ui(at, username="flow_user", email="flow@college.edu")
    assert any("Interview Setup" in h.value for h in at.header)

    proctor_chk = next(c for c in at.checkbox if "Strict Proctored" in c.label)
    proctor_chk.set_value(False).run()

    next(b for b in at.button if b.label == "Begin Mock Interview").click().run()
    assert not at.exception
    assert any("Interview Room" in h.value for h in at.header)

    next(b for b in at.button if b.label == "Submit Answer").click().run()
    assert not at.exception
    assert any("Please enter an answer" in err.value for err in at.error)

    at.text_area[0].set_value(
        "A Python list is mutable and uses square brackets, whereas a tuple is immutable "
        "and uses parentheses. For example, use tuples for fixed records or dictionary keys."
    ).run()
    next(b for b in at.button if b.label == "Submit Answer").click().run()
    assert not at.exception
    assert any("Question 1 Answer Delivered" in s.value for s in at.success)


def test_ui_proctored_mode_gates_questions(monkeypatch, tmp_path: Path) -> None:
    """Proctored Mode holds questions until verified or explicitly switched to Practice Mode."""
    monkeypatch.setenv("SMART_INTERVIEW_DB_PATH", str(tmp_path / "ui_proctor.db"))
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(tmp_path / "ui_proctor_users.json"))
    at = AppTest.from_file(APP_PATH, default_timeout=45)
    at.run()

    next(b for b in at.button if "Interview Setup" in b.label).click().run()
    _signup_via_ui(at, username="proctor_user", email="proctor@college.edu")

    next(b for b in at.button if b.label == "Begin Mock Interview").click().run()
    assert not at.exception
    assert any("Proctored Mode is active" in w.value for w in at.warning)

    next(b for b in at.button if "Switch Session to Practice Mode" in b.label).click().run()
    assert not at.exception
    assert any(b.label == "Submit Answer" for b in at.button)


def test_ui_demo_history_dashboard_renders(monkeypatch, tmp_path: Path) -> None:
    """After signing up, loading sample demo history renders KPIs and Plotly charts cleanly."""
    monkeypatch.setenv("SMART_INTERVIEW_DB_PATH", str(tmp_path / "ui_demo.db"))
    monkeypatch.setenv("SMART_INTERVIEW_USERS_FILE", str(tmp_path / "ui_demo_users.json"))
    at = AppTest.from_file(APP_PATH, default_timeout=45)
    at.run()

    next(b for b in at.button if "Log In / Sign Up" in b.label).click().run()
    _signup_via_ui(at, username="dash_user", email="dash@college.edu")

    next(b for b in at.button if "Load Sample Demo History" in b.label).click().run()
    assert not at.exception
    assert any(m.label == "Completed Sessions" and m.value == "3" for m in at.metric)
