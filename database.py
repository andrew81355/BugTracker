import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).with_name("bugs.db")



def connect_database():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def create_database():
    with closing(connect_database()) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS bugs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                severity TEXT NOT NULL,
                category TEXT NOT NULL,
                explanation TEXT NOT NULL DEFAULT '',
                suggested_fix TEXT NOT NULL DEFAULT '',
                possible_cause TEXT NOT NULL DEFAULT '',
                steps TEXT NOT NULL DEFAULT '',
                expected_result TEXT NOT NULL DEFAULT '',
                actual_result TEXT NOT NULL DEFAULT '',
                file_name TEXT,
                line_number INTEGER,
                source TEXT NOT NULL,
                priority INTEGER,
                status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'Resolved')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
def clear_priorities(connection):
    connection.execute("UPDATE bugs SET priority = NULL WHERE priority IS NOT NULL")
def save_bug(bug):
    with closing(connect_database()) as connection:
        cursor = connection.execute("""
            INSERT INTO bugs (
                title, description, severity, category, explanation, suggested_fix,
                possible_cause, steps, expected_result, actual_result, file_name, line_number, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bug["title"],
            bug["description"],
            bug["severity"],
            bug["category"],
            bug.get("explanation", ""),
            bug.get("suggested_fix", ""),
            bug.get("possible_cause", ""),
            bug.get("steps", ""),
            bug.get("expected_result", ""),
            bug.get("actual_result", ""),
            bug.get("file_name"),
            bug.get("line_number"),
            bug["source"],
        ))
        clear_priorities(connection)
        connection.commit()
        return cursor.lastrowid
def get_all_bugs():
    with closing(connect_database()) as connection:
        rows = connection.execute("SELECT * FROM bugs ORDER BY id DESC")  # sort by id
        return [dict(row) for row in rows]


def get_open_bugs():
    with closing(connect_database()) as connection:
        rows = connection.execute("SELECT * FROM bugs WHERE status = ? ORDER BY id", ("Open",))
        return [dict(row) for row in rows]