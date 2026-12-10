-- Clean layer: price bars converted from raw_prices, ready to use.
CREATE TABLE prices(
    symbol TEXT NOT NULL,
    timeframe TEXT NOT NULL,
    open_time TIMESTAMPTZ NOT NULL,       -- raw Unix seconds turned into a UTC timestamp
    open NUMERIC(10, 2) NOT NULL,
    high NUMERIC(10, 2) NOT NULL,
    low NUMERIC(10, 2) NOT NULL,
    close NUMERIC(10, 2) NOT NULL,
    tick_volume BIGINT NOT NULL,          -- used as volume, since real_volume is always 0
    spread INTEGER NOT NULL,              -- in points
    spread_usd NUMERIC(10, 2) NOT NULL,   -- spread converted to US dollars
    cleaned_at TIMESTAMPTZ NOT NULL,      -- when the row was cleaned
    PRIMARY KEY (symbol,timeframe,open_time)
);
