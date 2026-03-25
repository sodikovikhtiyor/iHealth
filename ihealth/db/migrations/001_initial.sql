-- iHealth initial database schema

CREATE TABLE IF NOT EXISTS user_profile (
    id INTEGER PRIMARY KEY,
    name TEXT,
    date_of_birth TEXT,
    sex TEXT,
    height_cm REAL,
    weight_kg REAL,
    blood_type TEXT,
    notes TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS conditions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',  -- active | resolved
    diagnosed_date TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS medications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    dosage TEXT,
    frequency TEXT,
    status TEXT NOT NULL DEFAULT 'active',  -- active | stopped
    start_date TEXT,
    end_date TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS allergies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    allergen TEXT NOT NULL,
    reaction TEXT,
    severity TEXT,  -- mild | moderate | severe
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS lab_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_name TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT,
    ref_range_low REAL,
    ref_range_high REAL,
    ref_range_text TEXT,
    flag TEXT NOT NULL DEFAULT 'normal',  -- normal | low | high
    test_date TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS symptoms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symptom TEXT NOT NULL,
    severity INTEGER NOT NULL DEFAULT 5,  -- 1-10
    body_area TEXT,
    duration TEXT,
    context TEXT,
    timestamp TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT NOT NULL,  -- user | assistant
    content TEXT NOT NULL,
    interface TEXT NOT NULL DEFAULT 'cli',  -- cli | telegram | api
    timestamp TEXT NOT NULL DEFAULT (datetime('now'))
);
