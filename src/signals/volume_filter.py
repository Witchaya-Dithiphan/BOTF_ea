import pandas as pd
import ta

def volume_signal(df: pd.DataFrame, volume_period: int) -> pd.DataFrame:
    """Add the average volume. The buy/sell rule is in apply_rules."""
    data = df.copy()
    data['volume_sma'] = ta.trend.sma_indicator(data['volume'], window=volume_period, fillna=False)
    return data
