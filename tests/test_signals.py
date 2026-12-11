import pandas as pd

from pipeline.signals import make_signals


def test_rules():
    # Bands at 90-110, EMA at 100, average volume 50
    bars = pd.DataFrame(
        {
            "close": [120, 80, 120, 100, 110],
            "tick_volume": [60, 60, 50, 60, 60],
            "ema200": 100.0,
            "bb_high": 110.0,
            "bb_low": 90.0,
            "volume_sma": 50.0,
        }
    )
    result = make_signals(bars)

    # buy, sell, volume not above average, no breakout, exactly on the band
    assert result["entry_signal"].tolist() == [1, -1, 0, 0, 0]
    assert result["status"].tolist() == ["pending", "pending", None, None, None]
