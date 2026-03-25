"""One-time migration from ihealth.db (SQLite) to Markdown files.

Usage:
    python scripts/migrate_sqlite_to_md.py

Reads all data from data/ihealth.db and writes it to Markdown files in data/.
Safe to re-run: it will overwrite existing Markdown files.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from ihealth.config import settings  # noqa: E402
from ihealth.db.markdown_store import MarkdownStore  # noqa: E402
from ihealth.db.models import (  # noqa: E402
    Allergy,
    Condition,
    ConversationMessage,
    Document,
    LabResult,
    Medication,
    Symptom,
    UserProfile,
)


def dict_from_row(row: sqlite3.Row) -> dict:
    return dict(zip(row.keys(), tuple(row)))


def migrate(db_path: Path, data_dir: Path) -> None:
    if not db_path.exists():
        print(f"No SQLite DB found at {db_path} — nothing to migrate.")
        return

    store = MarkdownStore(data_dir)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    print(f"Migrating {db_path} -> {data_dir}/")

    # --- Profile ---
    row = conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()
    if row:
        d = dict_from_row(row)
        d.pop("id", None)
        profile = UserProfile(**{k: v for k, v in d.items() if k in UserProfile.model_fields})
        store.upsert_profile(profile)
        print("  profile: migrated")
    else:
        print("  profile: (empty)")

    # --- Conditions ---
    rows = conn.execute("SELECT * FROM conditions ORDER BY created_at ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_condition(Condition(**{k: v for k, v in d.items() if k in Condition.model_fields}))
    print(f"  conditions: {len(rows)} records")

    # --- Medications ---
    rows = conn.execute("SELECT * FROM medications ORDER BY created_at ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_medication(Medication(**{k: v for k, v in d.items() if k in Medication.model_fields}))
    print(f"  medications: {len(rows)} records")

    # --- Allergies ---
    rows = conn.execute("SELECT * FROM allergies ORDER BY created_at ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_allergy(Allergy(**{k: v for k, v in d.items() if k in Allergy.model_fields}))
    print(f"  allergies: {len(rows)} records")

    # --- Lab Results ---
    rows = conn.execute("SELECT * FROM lab_results ORDER BY created_at ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_lab_result(LabResult(**{k: v for k, v in d.items() if k in LabResult.model_fields}))
    print(f"  lab_results: {len(rows)} records")

    # --- Symptoms ---
    rows = conn.execute("SELECT * FROM symptoms ORDER BY timestamp ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_symptom(Symptom(**{k: v for k, v in d.items() if k in Symptom.model_fields}))
    print(f"  symptoms: {len(rows)} records")

    # --- Conversations ---
    rows = conn.execute("SELECT * FROM conversations ORDER BY timestamp ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.save_message(
            ConversationMessage(**{k: v for k, v in d.items() if k in ConversationMessage.model_fields})
        )
    print(f"  conversations: {len(rows)} messages")

    # --- Documents ---
    rows = conn.execute("SELECT * FROM documents ORDER BY ingested_at ASC").fetchall()
    for row in rows:
        d = dict_from_row(row)
        d.pop("id", None)
        store.add_document(Document(**{k: v for k, v in d.items() if k in Document.model_fields}))
    print(f"  documents: {len(rows)} files")

    conn.close()
    print("\nMigration complete.")
    print(f"You can now delete data/ihealth.db if everything looks correct.")


if __name__ == "__main__":
    migrate(settings.db_path, settings.data_dir)
