from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict

DB_PATH = Path("app/data/app.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                description TEXT NOT NULL,
                attributes_json TEXT NOT NULL,
                annotation_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def insert_image(
    filename: str,
    stored_path: str,
    description: str,
    attributes: Dict[str, Any],
    annotations: Dict[str, Any],
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO images (filename, stored_path, description, attributes_json, annotation_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                filename,
                stored_path,
                description,
                json.dumps(attributes),
                json.dumps(annotations),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_images():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM images ORDER BY id DESC"
        ).fetchall()
    return rows


def get_image(image_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM images WHERE id = ?",
            (image_id,),
        ).fetchone()
    return row


def update_annotation(image_id: int, annotations: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE images SET annotation_json = ? WHERE id = ?",
            (json.dumps(annotations), image_id),
        )
        conn.commit()


def fetch_all_images():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                filename,
                stored_path,
                description,
                attributes_json,
                annotation_json
            FROM images
            ORDER BY id DESC
            """
        ).fetchall()

    results = []

    for row in rows:
        try:
            attributes = json.loads(row["attributes_json"]) if row["attributes_json"] else {}
        except Exception:
            attributes = {}

        try:
            annotations = json.loads(row["annotation_json"]) if row["annotation_json"] else {}
        except Exception:
            annotations = {}

        results.append(
            {
                "id": row["id"],
                "filename": row["filename"],
                "image_url": f"/uploads/{Path(row['stored_path']).name}",
                "description": row["description"],
                "attributes": attributes,
                "annotations": annotations,
            }
        )

    return results