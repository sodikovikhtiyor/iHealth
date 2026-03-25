-- Medical documents table (lab results, prescriptions, imaging reports, etc.)

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    doc_type TEXT NOT NULL DEFAULT 'other',  -- lab_results | doctor_notes | prescription | imaging | other
    doc_date TEXT NOT NULL,
    content TEXT NOT NULL,
    source_file TEXT,
    ingested_at TEXT NOT NULL DEFAULT (datetime('now'))
);
