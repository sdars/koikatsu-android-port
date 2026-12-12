# QEMU/Android ARM64 knowledge catalog

This directory is the durable, searchable index for the Koikatsu Sunshine
ARM64 QEMU port. The Markdown files remain the source of truth; the SQLite file
is generated from them and from curated facts in `build_db.py`.

## Rebuild

```bash
python3 qemu_port/catalog/build_db.py
```

No external Python packages are required. The script uses the standard library
and intentionally excludes credentials, APK binaries and disk images from the
database body.

## Tables

| table | purpose |
|---|---|
| `documents` | every tracked Markdown, text, script and patch source file, with SHA256 |
| `documents_fts` | FTS5 full-text index over path, title and body |
| `issues` | symptom, root cause, fix and status for each failure mode |
| `experiments` | dated host/configuration/observation/conclusion records |
| `commands` | known-good launch, serial, screenshot and offline-mount commands |
| `ports` | serial, bridge, gdbstub and monitor ports |
| `config` | stable emulator/guest/APK values |
| `artifacts` | patches, images and evidence files with hashes where available |

## Query examples

```sql
-- Everything mentioning PackageManager, ranked by FTS5
SELECT path, title
FROM documents_fts
WHERE documents_fts MATCH 'PackageManager'
ORDER BY rank;

-- Open issues and their evidence
SELECT id, title, evidence_path
FROM issues
WHERE status='open';

-- Stable runtime values
SELECT key, value FROM config ORDER BY key;
```

## Maintenance rule

When a new QEMU experiment is run, append a dated record to
`docs/experiment_log_YYYY-MM-DD.md`, update the relevant issue row in
`build_db.py` if the root cause changes, then rebuild the database. Keep large
disk images and APK files out of the database; store their paths, sizes and
SHA256 values in `artifacts` instead.
