"""Extract hourly price bars from MetaTrader 5 and load them into raw_prices.

Run from the project root:  python -m pipeline.extract
Needs the MT5 terminal to be open. Safe to run again: bars already stored are skipped.
"""
import os

import MetaTrader5 as mt5
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

from pipeline.db import get_engine

load_dotenv()
SYMBOL = os.environ["MT5_SYMBOL"]


def extract(count=5):
    """Return the last `count` closed H1 bars as a DataFrame shaped like raw_prices."""
    if not mt5.initialize():
        raise SystemExit(f"MT5 not available: {mt5.last_error()}")

    mt5.symbol_select(SYMBOL, True)
    # Start at position 1: position 0 is the bar still forming, its prices can change.
    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 1, count)
    mt5.shutdown()

    # MT5 returns None instead of raising when the request fails.
    if rates is None:
        raise SystemExit("no data from MT5")

    df = pd.DataFrame(rates)
    # Columns MT5 does not send.
    df["symbol"] = SYMBOL
    df["timeframe"] = "H1"
    df["fetched_at"] = pd.Timestamp.now(tz="UTC")

    return df


def load(df):
    """Insert the bars into raw_prices, skipping the ones already there."""
    engine = get_engine()

    # ON CONFLICT DO NOTHING + the table's primary key make this idempotent.
    sql = text("""
        INSERT INTO raw_prices (symbol, timeframe, time, open, high, low, close, tick_volume, spread, real_volume, fetched_at)
        VALUES (:symbol, :timeframe, :time, :open, :high, :low, :close, :tick_volume, :spread, :real_volume, :fetched_at)
        ON CONFLICT DO NOTHING
    """)

    # One transaction: all rows are saved, or none if something fails.
    with engine.begin() as conn:
        result = conn.execute(sql, df.to_dict("records"))

    print(f"fetched {len(df)}, inserted {result.rowcount}")


# Runs only when this file is executed, not when another module imports it.
if __name__ == "__main__":
    df = extract()
    load(df)
