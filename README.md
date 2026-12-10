# BTC Data Pipeline

An hourly ETL pipeline for Bitcoin price data. It pulls BTCUSD 1-hour candles from MetaTrader 5, checks their quality, stores them in PostgreSQL, and turns them into trading signals that are executed on a demo account.

> **Status: in progress.** See [Progress](#progress) for what works today.

## Architecture

```mermaid
flowchart LR
    MT5[MetaTrader 5<br/>demo account] -->|extract| RAW[(raw_prices)]
    RAW -->|clean| P[(prices)]
    P --> Q{quality<br/>checks}
    Q -->|pass| F[(features)]
    F --> S[(signals)]
    S --> EX[executor]
    EX -->|orders| MT5
    MT5 -->|sync deals| D[(deals)]
```

Airflow runs the pipeline every hour. The executor is a separate process that reads new signals from the database and sends the orders.

## Design decisions

| Decision | Why |
|---|---|
| Keep raw data untouched | Data can be reprocessed without fetching it again |
| Idempotent loads (primary key on symbol, timeframe, open time) | Rerunning an hour never creates duplicate rows |
| Quality checks before features | Bad or stale data never produces a signal |
| Airflow does not send orders | A retried task could send the same order twice |
| All timestamps in UTC | One timezone across the source, the database and the scheduler |
| Database in Docker, bound to localhost, with a non-superuser app account | Reproducible setup with limited access |

## Tech stack

Python, pandas, PostgreSQL, Apache Airflow, Docker Compose, MetaTrader 5

## Progress

- [x] Trading strategy and backtest engine (`src/`, `scripts/run_backtest.py`)
- [x] PostgreSQL with Docker Compose
- [ ] Database schema and migrations
- [ ] Extract and clean
- [ ] Data quality checks
- [ ] Features and signals
- [ ] Airflow orchestration
- [ ] Order execution on the demo account
- [ ] Tests and CI

## Run the database

Requires Docker.

```bash
cp .env.example .env        # then set your own passwords
docker compose up -d --wait
```

PostgreSQL is now available at `localhost:5433`.

## Disclaimer

A learning project that trades on a demo account only. It is not financial advice.
