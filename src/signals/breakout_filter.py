import pandas as pd
import ta

def breakout_signal(df: pd.DataFrame, window: int, window_dev: float) -> pd.DataFrame:
    """Add the Bollinger Bands. The buy/sell rule is in apply_rules."""
    data = df.copy()
    bb = ta.volatility.BollingerBands(data['close'], window=window, window_dev=window_dev)

    data['bb_high'] = bb.bollinger_hband()
    data['bb_low'] = bb.bollinger_lband()
    return data
