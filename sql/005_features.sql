-- Feature layer: indicators computed from prices, one row per bar.
CREATE TABLE features (
    -- Same key as prices
    symbol TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    open_time TIMESTAMPTZ NOT NULL,

    -- Computed values. Nullable: early bars lack enough history (warm-up).
    -- DOUBLE PRECISION so results are not rounded to 2 decimals.
    ema200 DOUBLE PRECISION,       -- 200-bar exponential moving average of close
    bb_high DOUBLE PRECISION,      -- upper Bollinger Band
    bb_low DOUBLE PRECISION,       -- lower Bollinger Band
    volume_sma DOUBLE PRECISION,   -- average tick volume
    atr DOUBLE PRECISION,          -- average true range (volatility)
    sl_distance DOUBLE PRECISION,  -- stop-loss distance derived from ATR

    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- One row per bar, so reruns cannot create duplicates
    PRIMARY KEY (symbol, timeframe, open_time),

    -- A feature row needs its price bar, and is deleted along with it
    FOREIGN KEY (symbol, timeframe, open_time)
        REFERENCES prices ON DELETE CASCADE
);
