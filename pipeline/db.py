"""Database connection shared by every pipeline step."""
import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine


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
