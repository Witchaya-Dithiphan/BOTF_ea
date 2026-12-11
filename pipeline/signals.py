"""Decide buy / sell / nothing for each bar and store it in signals.

Run from the project root:  python -m pipeline.signals
Indicators are read from features, not recomputed. The rules are apply_rules()
in src/, the same ones the backtest uses. Safe to rerun: a bar that already has
a signal is left untouched.
"""
import pandas as pd

from pipeline.db import get_engine, load_to_db
from src.core.strategy_engine import apply_rules

# Warm-up bars have no EMA200 yet, so no decision can be made for them.
READ_FEATURES = """
    SELECT f.*, p.close, p.tick_volume
    FROM features f
    JOIN prices p USING (symbol, timeframe, open_time)
    WHERE f.ema200 IS NOT NULL
    ORDER BY f.open_time
"""

INSERT_SIGNALS = """
    INSERT INTO signals (
        symbol, timeframe, open_time,
        breakout_signal, trend_signal, volume_signal, entry_signal, status
    )
    VALUES (
        :symbol, :timeframe, :open_time,
        :breakout_signal, :trend_signal, :volume_signal, :entry_signal, :status
    )
    ON CONFLICT DO NOTHING
"""


def make_signals(df):
    """Return the bars with signal columns and the order status added."""
    # apply_rules expects a column called "volume".
    data = apply_rules(df.rename(columns={"tick_volume": "volume"}))

    # Only a buy or sell needs an order. Everything else has no status (NULL).
    data["status"] = None
    data.loc[data["entry_signal"] != 0, "status"] = "pending"
    return data


if __name__ == "__main__":
    df = make_signals(pd.read_sql(READ_FEATURES, get_engine()))
    inserted = load_to_db(df, INSERT_SIGNALS)
    print(f"read {len(df)}, inserted {inserted}")
