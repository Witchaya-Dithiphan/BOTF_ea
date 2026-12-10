"""Apply the SQL files in sql/ to the database, each one only once.

Run from the project root:  python scripts/migrate.py
Safe to run again: files already recorded in schema_migrations are skipped.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

# Read database settings from .env, so no password is written in the code.
load_dotenv()

# URL.create handles special characters in the password for us.
url = URL.create(
    drivername="postgresql+psycopg",    # PostgreSQL through the psycopg 3 driver
    username = os.environ["DB_USER"],
    password = os.environ["DB_PASSWORD"],
    host = os.environ["DB_HOST"],
    port = os.environ["DB_PORT"],
    database = os.environ["DB_NAME"],

)
engine = create_engine(url)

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
