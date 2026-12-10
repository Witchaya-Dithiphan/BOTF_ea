-- Raw layer: price bars stored exactly as MetaTrader 5 returns them.
-- Nothing is transformed here, so later layers can be rebuilt
-- without fetching from MT5 again.
CREATE TABLE raw_prices(
    symbol TEXT NOT NULL,                -- e.g. BTCUSD
    timeframe TEXT NOT NULL,             -- e.g. H1
    time BIGINT NOT NULL,                -- bar open time as Unix seconds (UTC)
    open NUMERIC(10, 2) NOT NULL,        -- NUMERIC keeps prices exact
    high NUMERIC(10, 2) NOT NULL,
    low NUMERIC(10, 2) NOT NULL,
    close NUMERIC(10, 2) NOT NULL,
    tick_volume BIGINT NOT NULL,         -- number of price changes in the bar
    spread INTEGER NOT NULL,             -- bid/ask gap in points
    real_volume BIGINT NOT NULL,         -- traded volume (this broker sends 0)
    fetched_at TIMESTAMPTZ NOT NULL,     -- when we pulled the row
    -- One row per bar: loading the same bar twice cannot create a duplicate.
    PRIMARY KEY (symbol,timeframe,time)
);
