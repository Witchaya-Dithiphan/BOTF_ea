import pandas as pd
import ta

def trend_signal(df: pd.DataFrame, ema_period: int) -> pd.DataFrame:
    """Add the EMA used to judge the trend. The buy/sell rule is in apply_rules."""
    data = df.copy()
    data['ema200'] = ta.trend.ema_indicator(data['close'], window=ema_period, fillna=False)
    return data
