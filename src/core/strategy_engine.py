import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))

import config as cfg

from src.signals.breakout_filter import breakout_signal
from src.signals.trend_filter import trend_signal
from src.signals.volume_filter import volume_signal
import pandas as pd


def apply_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Turn indicators into signals: 1 = buy, -1 = sell, 0 = nothing.

    Needs close, volume, ema200, bb_high, bb_low and volume_sma. The backtest
    and the pipeline both call this, so the trading rules exist only here.
    """
    data = df.copy()

    # Price broke out above or below the Bollinger Bands
    data['breakout_signal'] = 0
    data.loc[data['close'] > data['bb_high'], 'breakout_signal'] = 1
    data.loc[data['close'] < data['bb_low'], 'breakout_signal'] = -1

    # Price is above or below the long-term average
    data['trend_signal'] = 0
    data.loc[data['close'] > data['ema200'], 'trend_signal'] = 1
    data.loc[data['close'] < data['ema200'], 'trend_signal'] = -1

    # Volume is above average. It confirms a move in either direction.
    data['volume_signal'] = 0
    data.loc[data['volume'] > data['volume_sma'], 'volume_signal'] = 1

    # Enter only when all three agree
    confirmed = data['volume_signal'] == 1
    data['entry_signal'] = 0
    data.loc[confirmed & (data['breakout_signal'] == 1) & (data['trend_signal'] == 1), 'entry_signal'] = 1
    data.loc[confirmed & (data['breakout_signal'] == -1) & (data['trend_signal'] == -1), 'entry_signal'] = -1

    return data


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Compute the indicators, then apply the rules. Used by the backtest."""
    data = df.copy()
    data = breakout_signal(data,cfg.BB_WINDOW,cfg.BB_WINDOW_DEV)
    data = trend_signal(data,cfg.EMA_PERIOD)
    data = volume_signal(data,cfg.VOLUME_PERIOD)
    data = apply_rules(data)

    data = data.dropna().reset_index(drop=True)

    return data
