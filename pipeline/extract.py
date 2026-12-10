import os

import MetaTrader5 as mt5
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

load_dotenv()
SYMBOL = os.environ["MT5_SYMBOL"]                      # ชื่อ symbol จาก .env

if not mt5.initialize():
    raise SystemExit(f"MT5 not available: {mt5.last_error()}")

mt5.symbol_select(SYMBOL, True)
rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 1, 5)
mt5.shutdown()

if rates is None:
    raise SystemExit("no data from MT5")

df = pd.DataFrame(rates)
df['symbol']  = SYMBOL
df['timeframe']  = "H1" 
df['fetched_at']  = pd.Timestamp.now(tz="UTC")                        # แปลง rates เป็น DataFrame

url = URL.create(
    drivername="postgresql+psycopg",    # PostgreSQL through the psycopg 3 driver
    username = os.environ["DB_USER"],
    password = os.environ["DB_PASSWORD"],
    host = os.environ["DB_HOST"],
    port = os.environ["DB_PORT"],
    database = os.environ["DB_NAME"],

)
engine = create_engine(url)

sql = text("""
    INSERT INTO raw_prices (symbol, timeframe, time, open, high, low, close, tick_volume, spread, real_volume, fetched_at )
    VALUES (:symbol, :timeframe, :time, :open, :high, :low, :close, :tick_volume, :spread, :real_volume, :fetched_at )
    ON CONFLICT DO NOTHING
""")

with engine.begin() as conn:
    result = conn.execute(sql, df.to_dict("records"))

print(f"fetched {len(df)}, inserted {result.rowcount}")