"""Clean the raw bars in raw_prices and load them into prices.

Run from the project root:  python -m pipeline.clean
Safe to run again: bars already in prices are skipped, never overwritten.
To rebuild rows after fixing a bug here, delete them from prices and run again.
"""
import pandas as pd

from pipeline.db import get_engine, load_to_db

engine = get_engine()

INSERT_PRICES = """
    INSERT INTO prices (symbol, timeframe, open_time, open, high, low, close, tick_volume, spread, spread_usd, cleaned_at)
    VALUES (:symbol, :timeframe, :open_time, :open, :high, :low, :close, :tick_volume, :spread, :spread_usd, :cleaned_at)
    ON CONFLICT DO NOTHING
"""


def extract_from_raw():
    """Read the bars stored in raw_prices."""
    sql = "SELECT * FROM raw_prices ORDER BY time"
    return pd.read_sql(sql, engine)


def transform(df):
    """Turn raw bars into the shape of the prices table."""
    # MT5 sends the bar open time as Unix seconds in UTC.
    df["open_time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    # spread is in points; one BTCUSD point is 0.01 USD.
    df["spread_usd"] = df["spread"] * 0.01
    df["cleaned_at"] = pd.Timestamp.now(tz="UTC")
    return df


if __name__ == "__main__":
    df = extract_from_raw()
    df = transform(df)
    inserted = load_to_db(df, INSERT_PRICES)
    print(f"read {len(df)}, inserted {inserted}")
