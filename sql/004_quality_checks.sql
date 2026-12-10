-- History of data quality checks: one row per check per run.
CREATE TABLE quality_checks(
    id SERIAL PRIMARY KEY,
    run_id TEXT,                              -- not used yet, will hold the Airflow run id
    checked_at TIMESTAMPTZ DEFAULT now(),
    check_name TEXT NOT NULL,                 -- e.g. missing_bars
    severity TEXT NOT NULL,                   -- fail stops the pipeline, warn only records
    n_rows INTEGER NOT NULL,                  -- problems found, 0 means passed
    detail TEXT                               -- not used yet
);
