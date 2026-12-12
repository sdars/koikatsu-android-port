-- Koikatsu Sunshine ARM64 QEMU knowledge base schema.
-- The database is intentionally documentation-only: no guest credentials or
-- transient session data are stored here.

PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    body TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
    path, title, body, content='documents', content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
    INSERT INTO documents_fts(rowid, path, title, body)
    VALUES (new.id, new.path, new.title, new.body);
END;
CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
    INSERT INTO documents_fts(documents_fts, rowid, path, title, body)
    VALUES ('delete', old.id, old.path, old.title, old.body);
END;
CREATE TRIGGER IF NOT EXISTS documents_au AFTER UPDATE ON documents BEGIN
    INSERT INTO documents_fts(documents_fts, rowid, path, title, body)
    VALUES ('delete', old.id, old.path, old.title, old.body);
    INSERT INTO documents_fts(rowid, path, title, body)
    VALUES (new.id, new.path, new.title, new.body);
END;

CREATE TABLE IF NOT EXISTS issues (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    symptom TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    fix TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'mitigated', 'fixed', 'known')),
    evidence_path TEXT
);

CREATE TABLE IF NOT EXISTS experiments (
    id TEXT PRIMARY KEY,
    date_utc TEXT NOT NULL,
    host TEXT NOT NULL,
    configuration TEXT NOT NULL,
    observed TEXT NOT NULL,
    conclusion TEXT NOT NULL,
    evidence_path TEXT
);

CREATE TABLE IF NOT EXISTS commands (
    id TEXT PRIMARY KEY,
    category TEXT NOT NULL,
    command TEXT NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS artifacts (
    path TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    sha256 TEXT,
    bytes INTEGER,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ports (
    port INTEGER PRIMARY KEY,
    protocol TEXT NOT NULL,
    purpose TEXT NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    source TEXT NOT NULL
);
