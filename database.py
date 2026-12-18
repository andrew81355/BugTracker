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
        columns = [row["name"] for row in connection.execute("PRAGMA table_info(bugs)")]
        if "priority_reason" not in columns:
            # add column
            connection.execute("ALTER TABLE bugs ADD COLUMN priority_reason TEXT")
def clear_priorities(connection):
    connection.execute("UPDATE bugs SET priority = NULL, priority_reason = NULL WHERE priority IS NOT NULL")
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
def search_bugs(bugs, query, severity, category, status):
    results = []
    query = query.strip().casefold()  # lowcase and remove whitespace
    for bug in bugs:
        if query not in bug["description"].casefold():
            continue
        if severity != "All" and bug["severity"] != severity:  # all - any severity
            continue
        if category != "All" and bug["category"] != category: # filter by category
            continue
        if status != "All" and bug["status"] != status:
            continue
        results.append(bug)
    return results
def update_status(bug_id, status):
    if status not in ("Open", "Resolved"):
        raise ValueError("Invalid status.")
    with closing(connect_database()) as connection:
        updated = connection.execute("UPDATE bugs SET status = ? WHERE id = ?", (status, bug_id)).rowcount #count of rows changed
        if updated:
            clear_priorities(connection)
        connection.commit()
        return updated == 1
def delete_bug(bug_id):
    with closing(connect_database()) as connection:
        deleted = connection.execute("DELETE FROM bugs WHERE id = ?", (bug_id,)).rowcount
        if deleted:
            clear_priorities(connection)  # to avoid gaps after deletion
        connection.commit()
        return deleted == 1
# get new top of bugs from ai with reqaosn
def update_priorities(ranking, selected_ids):
    ids = [item["id"] for item in ranking]
    if not ids or sorted(ids) != sorted(set(selected_ids)):
        raise ValueError("The ranking must contain each selected report once.") 
    with closing(connect_database()) as connection: 
        clear_priorities(connection) # clear last rating
        for position, item in enumerate(ranking, start=1):
            cursor = connection.execute(
                "UPDATE bugs SET priority = ?, priority_reason = ? WHERE id = ? AND status = 'Open'",
                (position, item["reason"], item["id"]),
            )
            if cursor.rowcount != 1:
                raise ValueError("Open reports changed. Refresh and retry.")
        connection.commit()