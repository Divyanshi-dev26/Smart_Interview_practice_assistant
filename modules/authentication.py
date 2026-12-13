"""User authentication, salted bcrypt hashing, and persistent file + SQLite storage."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import bcrypt

from database.db import DatabaseManager

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_USERS_FILE = PROJECT_ROOT / "data" / "users_store.json"

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
GENERIC_LOGIN_ERROR = "Invalid credentials. Please check your username/email and password."


def get_users_store_path(users_file: str | Path | None = None) -> Path:
    """Resolve the persistent user credentials store file path."""
    if users_file is not None:
        return Path(users_file)
    override = os.getenv("SMART_INTERVIEW_USERS_FILE", "").strip()
    return Path(override) if override else DEFAULT_USERS_FILE


def load_users_from_file(users_file: str | Path | None = None) -> list[dict[str, Any]]:
    """Load saved registered user records (with hashed passwords) from JSON file."""
    path = get_users_store_path(users_file)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (ValueError, OSError):
        return []


def save_user_to_file(user: dict[str, Any], users_file: str | Path | None = None) -> None:
    """Persist a registered user record (hashed password only) to the JSON user store."""
    if user.get("is_guest"):
        return
    path = get_users_store_path(users_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    records = load_users_from_file(path)
    clean_entry = {
        "username": user["username"],
        "email": user["email"].lower(),
        "password_hash": user["password_hash"],
        "created_at": user.get("created_at", ""),
    }
    updated = [
        r for r in records
        if r.get("username", "").lower() != clean_entry["username"].lower()
        and r.get("email", "").lower() != clean_entry["email"]
    ]
    updated.append(clean_entry)
    path.write_text(json.dumps(updated, indent=2, ensure_ascii=False), encoding="utf-8")


def sync_users_from_file(db: DatabaseManager, users_file: str | Path | None = None) -> int:
    """Restore any registered users from the JSON user store into SQLite if missing."""
    records = load_users_from_file(users_file)
    synced = 0
    for rec in records:
        uname = str(rec.get("username", "")).strip()
        email = str(rec.get("email", "")).strip().lower()
        pw_hash = str(rec.get("password_hash", "")).strip()
        if not uname or not email or not pw_hash:
            continue
        if db.get_user_by_username(uname) is None and db.get_user_by_email(email) is None:
            db.create_user(username=uname, email=email, password_hash=pw_hash, is_guest=False)
            synced += 1
    return synced


def hash_password(password: str) -> str:
    """Hash a plaintext password using salted bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def validate_registration_input(username: str, email: str, password: str) -> str | None:
    """Validate registration fields; return an error message or None if valid."""
    clean_user = username.strip()
    clean_email = email.strip()
    if not USERNAME_RE.match(clean_user):
        return "Username must be 3-30 characters using letters, numbers, or underscores."
    if not EMAIL_RE.match(clean_email):
        return "Please enter a valid email address."
    if len(password) < 6:
        return "Password must be at least 6 characters long."
    return None


def register_user(
    db: DatabaseManager,
    username: str,
    email: str,
    password: str,
    users_file: str | Path | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Register a new user in both SQLite and the persistent JSON users file."""
    sync_users_from_file(db, users_file)
    validation_error = validate_registration_input(username, email, password)
    if validation_error:
        return False, validation_error, None

    clean_user = username.strip()
    clean_email = email.strip().lower()

    if db.get_user_by_username(clean_user):
        return False, "That username is already taken.", None
    if db.get_user_by_email(clean_email):
        return False, "An account with that email already exists.", None

    user_id = db.create_user(
        username=clean_user,
        email=clean_email,
        password_hash=hash_password(password),
        is_guest=False,
    )
    user = db.get_user_by_id(user_id)
    if user:
        save_user_to_file(user, users_file)
    return True, "Account created and saved! You can log in directly next time.", user


def authenticate_user(
    db: DatabaseManager,
    identifier: str,
    password: str,
    users_file: str | Path | None = None,
) -> tuple[bool, str, dict[str, Any] | None]:
    """Authenticate by username or email using SQLite synced with the persistent user file."""
    sync_users_from_file(db, users_file)
    clean_identifier = identifier.strip()
    if not clean_identifier or not password:
        return False, "Please enter both username/email and password.", None

    user = db.get_user_by_username(clean_identifier) or db.get_user_by_email(clean_identifier)
    if not user or user.get("is_guest"):
        return False, GENERIC_LOGIN_ERROR, None

    if not verify_password(password, user["password_hash"]):
        return False, GENERIC_LOGIN_ERROR, None

    return True, f"Welcome back, {user['username']}!", user


def get_or_create_guest_user(db: DatabaseManager) -> dict[str, Any]:
    """Return a shared local guest profile for backend/test utilities if needed."""
    existing = db.get_user_by_username("guest_learner")
    if existing:
        return existing
    user_id = db.create_user(
        username="guest_learner",
        email="guest@local.practice",
        password_hash=hash_password("guest-local-only-not-for-login"),
        is_guest=True,
    )
    user = db.get_user_by_id(user_id)
    assert user is not None
    return user
