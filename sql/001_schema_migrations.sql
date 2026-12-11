-- Keeps track of which files in sql/ have already been applied,
-- so scripts/migrate.py runs each one only once.
CREATE TABLE schema_migrations (
    filename TEXT PRIMARY KEY,                 -- e.g. 002_raw_prices.sql
    applied_at TIMESTAMPTZ DEFAULT now()       -- filled in by the database
);
