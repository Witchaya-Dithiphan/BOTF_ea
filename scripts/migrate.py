"""Apply the SQL files in sql/ to the database, each one only once.

Run from the project root:  python -m scripts.migrate
Safe to run again: files already recorded in schema_migrations are skipped.
"""
from pathlib import Path

from sqlalchemy import text

from pipeline.db import get_engine

engine = get_engine()

# Step 1: find out which files were applied before.
with engine.connect() as conn:
    # to_regclass returns NULL when the table does not exist (the very first run).
    exists = conn.execute(text("SELECT to_regclass('schema_migrations')")).scalar()

    applied = set()
    if exists:
        rows = conn.execute(text("SELECT filename FROM schema_migrations"))
        applied = set(rows.scalars())

# Step 2: run the new files in order of their number prefix.
files = sorted(Path("sql").glob("*.sql"))
for f in files:
    if f.name in applied:
        print("skip", f.name)
    else:
        # engine.begin() is one transaction: the SQL and its record are saved
        # together, or neither is saved if something fails.
        with engine.begin() as conn:
            conn.exec_driver_sql(f.read_text(encoding="utf-8"))
            conn.execute(
                text("INSERT INTO schema_migrations (filename) VALUES (:name)"),
                {"name": f.name},
            )
        print("applied", f.name)
