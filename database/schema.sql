PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_guest INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,
    category TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    question_text TEXT NOT NULL,
    expected_concepts TEXT NOT NULL,
    reference_outline TEXT NOT NULL,
    is_generated INTEGER NOT NULL DEFAULT 0,
    UNIQUE(role, difficulty, question_text)
);

CREATE TABLE IF NOT EXISTS interview_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    experience_level TEXT NOT NULL DEFAULT 'Entry-Level',
    difficulty TEXT NOT NULL,
    question_count INTEGER NOT NULL DEFAULT 5,
    status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
    termination_reason TEXT,
    proctor_enabled INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    overall_score REAL,
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS answers (
    answer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    answer_text TEXT NOT NULL,
    input_mode TEXT NOT NULL DEFAULT 'text',
    submitted_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES interview_sessions (session_id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions (question_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS evaluations (
    evaluation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    answer_id INTEGER NOT NULL UNIQUE,
    relevance_score REAL NOT NULL,
    coverage_score REAL NOT NULL,
    completeness_score REAL NOT NULL,
    clarity_score REAL NOT NULL,
    total_score REAL NOT NULL,
    covered_concepts TEXT NOT NULL,
    missing_concepts TEXT NOT NULL,
    feedback TEXT NOT NULL,
    evaluated_at TEXT NOT NULL,
    FOREIGN KEY (answer_id) REFERENCES answers (answer_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS proctor_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    details TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES interview_sessions (session_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resume_profiles (
    profile_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    detected_skills TEXT NOT NULL,
    recommended_roles TEXT NOT NULL,
    recommended_topics TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assistant_interactions (
    interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    question_id INTEGER,
    speaker TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES interview_sessions (session_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON interview_sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_answers_session_id ON answers (session_id);
CREATE INDEX IF NOT EXISTS idx_questions_role_diff ON questions (role, difficulty);
CREATE INDEX IF NOT EXISTS idx_proctor_session ON proctor_events (session_id);
CREATE INDEX IF NOT EXISTS idx_assistant_session ON assistant_interactions (session_id);
