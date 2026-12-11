-- Signal layer: the trading decision for every bar, including "do nothing",
-- so we can always explain why a bar was or was not traded.
CREATE TABLE signals (
    symbol TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    open_time TIMESTAMPTZ NOT NULL,

    -- 1 = buy, -1 = sell, 0 = nothing. NULL = not enough history to decide.
    breakout_signal INTEGER,   -- close broke out of the Bollinger Bands
    trend_signal    INTEGER,   -- close above or below EMA200
    volume_signal   INTEGER,   -- 1 if volume is above its average, else 0
    entry_signal    INTEGER,   -- final decision: all three agree

    -- Order progress for the executor, e.g. 'pending', 'sent', 'expired'.
    -- NULL when there is nothing to trade.
    status TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- One decision per bar, so reruns cannot create a second signal.
    -- No foreign key to prices on purpose: this is the decision history and
    -- must survive when price rows are deleted and rebuilt.
    PRIMARY KEY (symbol, timeframe, open_time)
);
