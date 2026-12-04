
import sqlite3
import json

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "leo_memory.db"


def get_connection():
    """Create a SQLite database connection."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create student and learning session tables."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                learning_level TEXT DEFAULT 'beginner',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS learning_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                learning_level TEXT NOT NULL,
                quiz_score REAL,
                total_marks REAL,
                needs_reteaching INTEGER DEFAULT 0,
                strengths TEXT,
                weak_areas TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_sessions_student_topic
            ON learning_sessions(student_id, topic)
        """)

    print("Leo Memory Database initialized.")


def get_or_create_student(
    student_name: str,
    learning_level: str = "beginner"
) -> int:
    """Find an existing student or create a new student."""

    if not student_name.strip():
        raise ValueError("Student name cannot be empty.")

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO students (
                name,
                learning_level,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)

            ON CONFLICT(name)
            DO UPDATE SET
                learning_level = excluded.learning_level,
                updated_at = excluded.updated_at
        """, (
            student_name.strip(),
            learning_level,
            now,
            now
        ))

        result = connection.execute("""
            SELECT id
            FROM students
            WHERE name = ?
        """, (student_name.strip(),)).fetchone()

        return result["id"]


def save_learning_session(
    student_name: str,
    topic: str,
    learning_level: str,
    quiz_score: float,
    total_marks: float,
    needs_reteaching: bool,
    strengths: list[str],
    weak_areas: list[str],
):
    """Save completed learning session and evaluation results."""

    student_id = get_or_create_student(
        student_name,
        learning_level
    )

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO learning_sessions (
                student_id,
                topic,
                learning_level,
                quiz_score,
                total_marks,
                needs_reteaching,
                strengths,
                weak_areas,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            student_id,
            topic,
            learning_level,
            quiz_score,
            total_marks,
            int(needs_reteaching),
            json.dumps(strengths, ensure_ascii=False),
            json.dumps(weak_areas, ensure_ascii=False),
            now
        ))

        return cursor.lastrowid


def get_student_history(
    student_name: str,
    limit: int = 5
) -> dict:
    """Retrieve previous learning sessions of a student."""

    with get_connection() as connection:

        student = connection.execute("""
            SELECT id, name, learning_level
            FROM students
            WHERE name = ?
        """, (student_name.strip(),)).fetchone()

        if student is None:
            return {
                "student": None,
                "sessions": []
            }

        sessions = connection.execute("""
            SELECT
                topic,
                learning_level,
                quiz_score,
                total_marks,
                needs_reteaching,
                strengths,
                weak_areas,
                created_at
            FROM learning_sessions
            WHERE student_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (student["id"], limit)).fetchall()

        history = []

        for session in sessions:
            item = dict(session)

            item["strengths"] = json.loads(
                item["strengths"] or "[]"
            )

            item["weak_areas"] = json.loads(
                item["weak_areas"] or "[]"
            )

            item["needs_reteaching"] = bool(
                item["needs_reteaching"]
            )

            history.append(item)

        return {
            "student": dict(student),
            "sessions": history
        }
