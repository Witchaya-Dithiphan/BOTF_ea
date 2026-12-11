"""Load older bars to fill the history, or to close a gap after the pipeline was off.

Run from the project root:  python -m pipeline.backfill
Needs the MT5 terminal to be open. Safe to run again: bars already stored are skipped.
"""
from pipeline.clean import INSERT_PRICES, extract_from_raw, transform
from pipeline.db import load_to_db
from pipeline.extract_mt5 import INSERT_RAW_PRICES, extract_from_mt5

if __name__ == "__main__":
    # 1. MT5 -> raw_prices. 5000 hourly bars is about 7 months.
    raw = extract_from_mt5(count=5000)
    inserted = load_to_db(raw, INSERT_RAW_PRICES)
    print(f"raw_prices: fetched {len(raw)}, inserted {inserted}")

    # 2. raw_prices -> prices, using the same cleaning code as the hourly run.
    df = transform(extract_from_raw())
    inserted = load_to_db(df, INSERT_PRICES)
    print(f"prices: read {len(df)}, inserted {inserted}")
