import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()


@st.cache_resource
def get_engine(db_key: str):
    """Membuat koneksi SQLAlchemy Engine ke MySQL untuk chinook atau classicmodels."""
    db_map = {
        "chinook": os.getenv("DB_CHINOOK", "chinook"),
        "classicmodels": os.getenv("DB_CLASSICMODELS", "classicmodels"),
    }
    if db_key not in db_map:
        raise ValueError("db_key harus 'chinook' atau 'classicmodels'")

    connection_url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        database=db_map[db_key],
    )
    return create_engine(connection_url, pool_pre_ping=True)


def run_query(db_key: str, query: str, params: dict | None = None) -> pd.DataFrame:
    """Menjalankan query SQL dan mengembalikan hasilnya sebagai DataFrame."""
    engine = get_engine(db_key)
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params)