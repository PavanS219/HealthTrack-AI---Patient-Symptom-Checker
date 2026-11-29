"""Saves and reads results in a small SQLite database. Values always go in as parameters (?)."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


def connect(database_path):
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row   # lets us read columns by name
    return connection


def create_table(database_path):
    database_path.parent.mkdir(parents=True, exist_ok=True)
    # "closing" shuts the connection afterwards, "with connection" saves the changes.
    with closing(connect(database_path)) as connection, connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS results (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   created_at TEXT NOT NULL,
                   symptoms TEXT NOT NULL,
                   predictions TEXT NOT NULL)"""
        )


def row_to_dict(row):
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "symptoms": json.loads(row["symptoms"]),
        "predictions": json.loads(row["predictions"]),
    }


def save_result(database_path, symptoms, predictions):
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(connect(database_path)) as connection, connection:
        cursor = connection.execute(
            "INSERT INTO results (created_at, symptoms, predictions) VALUES (?, ?, ?)",
            (created_at, json.dumps(symptoms), json.dumps(predictions)),
        )
        row = connection.execute("SELECT * FROM results WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return row_to_dict(row)


def list_results(database_path, limit=50):
    """Newest first."""
    with closing(connect(database_path)) as connection:
        rows = connection.execute("SELECT * FROM results ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [row_to_dict(row) for row in rows]


def get_result(database_path, result_id):
    """Returns None if there is no result with this id."""
    with closing(connect(database_path)) as connection:
        row = connection.execute("SELECT * FROM results WHERE id = ?", (result_id,)).fetchone()
    if row is None:
        return None
    return row_to_dict(row)
