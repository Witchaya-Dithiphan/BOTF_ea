"""Database connection shared by every pipeline step."""
import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text


def get_engine():
    """Create a SQLAlchemy engine from the settings in .env."""
    load_dotenv()
    # URL.create handles special characters in the password for us.
    url = URL.create(
        drivername="postgresql+psycopg",    # PostgreSQL through the psycopg 3 driver
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        database=os.environ["DB_NAME"],
    )
    return create_engine(url)


def load_to_db(df, sql):
    """Run `sql` once for each row of `df` and return how many rows were written.

    Column names in `df` fill the :placeholders in `sql`.
    """
    if df.empty:
        return 0

    # One transaction: all rows are saved, or none if something fails.
    with get_engine().begin() as conn:
        result = conn.execute(text(sql), df.to_dict("records"))

    return result.rowcount
