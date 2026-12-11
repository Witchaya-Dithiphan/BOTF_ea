"""Compute indicators from prices and store them in features.

Run from the project root:  python -m pipeline.features
The indicator formulas are the ones in src/, so the backtest and the pipeline
agree. Safe to rerun: bars that already have features are left untouched.
"""
import config as cfg
from pipeline.db import load_to_db
from pipeline.quality import read_prices
from src.risk.volatility_calc import calculate_volatility
from src.signals.breakout_filter import breakout_signal
from src.signals.trend_filter import trend_signal
from src.signals.volume_filter import volume_signal

INSERT_FEATURES = """
    INSERT INTO features (
        symbol, timeframe, open_time,
        ema200, bb_high, bb_low, volume_sma, atr, sl_distance
    )
    VALUES (
        :symbol, :timeframe, :open_time,
        :ema200, :bb_high, :bb_low, :volume_sma, :atr, :sl_distance
    )
    ON CONFLICT DO NOTHING
"""


def compute_features(df):
    """Return the bars with indicator columns added.

    The src/ functions also add *_signal columns. They are not stored here
    because INSERT_FEATURES does not name them.
    """
    # volume_signal expects a column called "volume".
    data = df.rename(columns={"tick_volume": "volume"})
    data = breakout_signal(data, cfg.BB_WINDOW, cfg.BB_WINDOW_DEV)
    data = trend_signal(data, cfg.EMA_PERIOD)
    data = volume_signal(data, cfg.VOLUME_PERIOD)
    data = calculate_volatility(data, cfg.ATR_PERIOD, cfg.SL_ATR_MULTIPLIER)

    # The ta library fills the first ATR bars with 0 instead of leaving them
    # empty. 0 would mean "no volatility", so mark them as missing.
    data.loc[data["atr"] == 0, ["atr", "sl_distance"]] = float("nan")
    return data


if __name__ == "__main__":
    df = compute_features(read_prices())

    # Turn NaN into None so Postgres stores NULL, not the value 'NaN'.
    df = df.astype(object).where(df.notna(), None)
    inserted = load_to_db(df, INSERT_FEATURES)
    print(f"read {len(df)}, inserted {inserted}")
