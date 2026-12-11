# BTC Data Pipeline

An ETL pipeline for hourly Bitcoin price data. It pulls BTCUSD 1-hour candles from MetaTrader 5, keeps the raw data, cleans it, checks its quality, computes features and produces trading signals, all stored in PostgreSQL.

> **Status: in progress.** The data pipeline works end to end and is run by hand. Hourly scheduling with Airflow and order execution on a demo account are designed but not built yet. See [Progress](#progress).

## Architecture

```mermaid
flowchart LR
    MT5[MetaTrader 5<br/>demo account] -->|extract| RAW[(raw_prices)]
    RAW -->|clean| P[(prices)]
    P --> Q{quality<br/>checks}
    Q --> QC[(quality_checks)]
    Q -->|pass| F[(features)]
    F --> S[(signals)]
    S -.-> EX[executor]
    EX -.->|orders| MT5
    MT5 -.->|sync results| D[(deals)]

    classDef planned stroke-dasharray: 5 5
    class EX,D planned
```

Dashed parts are planned.

| Step | Script | Reads | Writes | What it does |
|---|---|---|---|---|
| Extract | `pipeline/extract_mt5.py` | MetaTrader 5 | `raw_prices` | Loads the latest closed candles exactly as the broker sends them |
| Clean | `pipeline/clean.py` | `raw_prices` | `prices` | Converts Unix time to UTC timestamps and the spread to US dollars |
| Quality | `pipeline/quality.py` | `prices` | `quality_checks` | Validates the data and stops the run if it cannot be trusted |
| Features | `pipeline/features.py` | `prices` | `features` | Computes EMA200, Bollinger Bands, average volume and ATR |
| Signals | `pipeline/signals.py` | `features`, `prices` | `signals` | Decides buy, sell or nothing for each candle |
| Backfill | `pipeline/backfill.py` | MetaTrader 5 | `raw_prices`, `prices` | Loads the last 5,000 candles in one go |

## Data model

```mermaid
erDiagram
    raw_prices ||..o| prices : "cleaned into (no FK)"
    prices ||--o| features : "FK, cascade delete"
    prices ||..o| signals : "same candle (no FK)"

    raw_prices {
        text symbol PK
        text timeframe PK
        bigint time PK "Unix seconds, as sent"
        numeric open
        numeric high
        numeric low
        numeric close
        bigint tick_volume
        int spread
        bigint real_volume
        timestamptz fetched_at
    }

    prices {
        text symbol PK
        text timeframe PK
        timestamptz open_time PK "UTC"
        numeric open
        numeric high
        numeric low
        numeric close
        bigint tick_volume
        int spread "in points"
        numeric spread_usd
        timestamptz cleaned_at
    }

    features {
        text symbol PK,FK
        text timeframe PK,FK
        timestamptz open_time PK,FK
        double ema200 "NULL during warm-up"
        double bb_high
        double bb_low
        double volume_sma
        double atr
        double sl_distance
        timestamptz computed_at
    }

    signals {
        text symbol PK
        text timeframe PK
        timestamptz open_time PK
        int breakout_signal
        int trend_signal
        int volume_signal
        int entry_signal "1 buy, -1 sell, 0 none"
        text status "pending, or NULL if no trade"
        timestamptz created_at
        timestamptz updated_at
    }

    quality_checks {
        int id PK
        text run_id
        timestamptz checked_at
        text check_name
        text severity "fail or warn"
        int n_rows
        text detail
    }
```

A `schema_migrations` table records which files in `sql/` have already been applied.

## Design decisions

### Reliability

| Decision | Why |
|---|---|
| Keep a raw layer that is never modified | Data can be reprocessed without asking the broker again |
| Every load is idempotent: primary key on `(symbol, timeframe, open_time)` plus `ON CONFLICT DO NOTHING` | Rerunning a step or backfilling over existing data never creates duplicates |
| Cleaned rows are inserted, never updated. To fix data, delete the rows and rebuild them from raw | Features are deleted along with their price (`ON DELETE CASCADE`), so they cannot go stale |
| Schema changes are numbered SQL files applied by `scripts/migrate.py` | The database can be rebuilt the same way on any machine, without wiping data to add a table |
| All timestamps are UTC | An earlier version of the fetch script shifted times to UTC+7. The pipeline now uses one timezone everywhere |

### Data modelling

| Decision | Why |
|---|---|
| `features` has a foreign key to `prices`, but `signals` does not | Features can always be recomputed. Signals are the history of what the system decided, so they must survive when prices are rebuilt. The trade-off: the database cannot reject a signal that has no matching price |
| Prices are `NUMERIC`, computed indicators are `DOUBLE PRECISION` | Prices must be exact as the broker sent them. Indicators should not be rounded to 2 decimals |
| Warm-up values are `NULL`, not `0` | The indicator library returns an ATR of 0 for the first candles. That would mean a stop-loss distance of zero, so those rows are stored as missing |
| Store a signal for every candle, including "no trade" | It can always be explained why a candle was or was not traded |
| `tick_volume` is used as volume | `real_volume` from this broker is always 0 |

### Code

| Decision | Why |
|---|---|
| Trading rules live in one function, `apply_rules()` | The backtest and the pipeline cannot drift apart. Indicator math and trading decisions were previously mixed; after separating them, the backtest produced identical results on all 942 trades |
| Signals read from the `features` table instead of recomputing indicators | Each layer builds on the one before it |
| Connection settings come from `.env` | No host or password in the code |
| PostgreSQL runs in Docker, bound to localhost, with a non-superuser app account | Reproducible setup with limited access |

## Data quality checks

| Check | Severity | Catches |
|---|---|---|
| `high_below_low` | fail | A candle whose high is lower than its low |
| `price_not_positive` | fail | Zero or negative prices |
| `stale_data` | fail | The newest candle opened more than 2 hours ago |
| `missing_bars` | warn | Hours with no candle (counts candles, not gaps) |

Every run is saved to `quality_checks`. If a `fail` check finds a problem, the script exits with an error so that later steps can be stopped.

## Trading strategy

A breakout trend-following strategy on 1-hour candles. It buys only when all three agree:

1. The close is **above EMA200** (uptrend)
2. The close **breaks above the upper Bollinger Band** (20, 2)
3. Volume is **above its 20-candle average**

Selling is the mirror image. The stop-loss is 1.8 × ATR and the take-profit is 2.2 × the stop-loss distance. A separate backtest engine (`src/execution/`) simulates it using 1-minute data.

## Planned: orchestration and execution

Not built yet. This is the design.

- **Airflow** runs the steps every hour, with retries and catch-up for missed hours. Because the MetaTrader 5 library only works on Windows and Airflow runs in Docker, a small read-only service on the Windows host will pass candles to it.
- **A separate executor sends the orders, not Airflow.** A retried Airflow task could send the same order twice. The `signals` table is the contract: the pipeline writes `pending` signals and the executor picks them up.
- **Old signals expire.** After downtime, the executor must not trade on signals whose price has already passed.
- **Orders and results are stored separately.** `orders` is what the system asked for; `deals` is what the broker actually did, synced back for profit and loss queries.

## Run it

Requires Docker, Python, and a MetaTrader 5 terminal logged in to a demo account (Windows only).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirement.txt

copy .env.example .env             # then set your own passwords
docker compose up -d --wait        # PostgreSQL on localhost:5433
python -m scripts.migrate          # create the tables

python -m pipeline.backfill        # load history once
python -m pipeline.quality
python -m pipeline.features
python -m pipeline.signals
```

To add newer candles, run `pipeline.extract_mt5` and `pipeline.clean`, then the last three steps again.

Run the tests with `python -m pytest`.

## Project structure

```
pipeline/    ETL steps (extract, clean, quality, features, signals, backfill)
sql/         table definitions, applied in order
scripts/     migrations and backtest runners
src/         trading strategy, risk sizing and backtest engine
docker/      database initialisation
tests/       unit tests
```

## Tech stack

Python, pandas, SQLAlchemy, PostgreSQL, Docker Compose, MetaTrader 5. Apache Airflow is planned.

## Progress

- [x] Trading strategy and backtest engine
- [x] PostgreSQL with Docker Compose
- [x] Database schema and migrations
- [x] Extract, clean and backfill
- [x] Data quality checks
- [x] Features and signals
- [ ] Airflow orchestration
- [ ] Order execution on the demo account
- [ ] More tests and CI (trading rules are tested today)

## Known limitations

- The pipeline is run manually until Airflow is added.
- Features are recomputed over the whole table on every run. This is fine at a few thousand rows, but would need to be incremental at a larger scale.
- MetaTrader 5 ties the extract step to a Windows machine.

## Disclaimer

A learning project that uses a demo account only. It is not financial advice.
