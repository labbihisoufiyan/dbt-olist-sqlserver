import urllib.parse
from pathlib import Path

import pandas as pd
import pyodbc
from sqlalchemy import create_engine, text

# ---- À ADAPTER ----
SERVER = "SOUFIYANPC"
DATABASE = "olist"
DRIVER = "ODBC Driver 18 for SQL Server"  # ou 17, selon ce que tu as
# -------------------

CSV_DIR = Path("data/olist")

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def conn_str(db: str) -> str:
    return (
        f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={db};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;"
    )


# 1. Créer la base si elle n'existe pas
with pyodbc.connect(conn_str("master"), autocommit=True) as c:
    c.execute(f"IF DB_ID('{DATABASE}') IS NULL CREATE DATABASE [{DATABASE}]")
print(f"[OK] Base '{DATABASE}' prête")

# 2. Moteur SQLAlchemy
engine = create_engine(
    "mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(conn_str(DATABASE)),
    fast_executemany=True,
)

# 3. Créer le schéma raw
with engine.begin() as conn:
    conn.execute(text("IF SCHEMA_ID('raw') IS NULL EXEC('CREATE SCHEMA raw')"))
print("[OK] Schéma 'raw' prêt")

# 4. Charger les CSV
for table, filename in TABLES.items():
    path = CSV_DIR / filename
    if not path.exists():
        print(f"[MANQUANT] {path}")
        continue
    df = pd.read_csv(path)
    df.to_sql(table, engine, schema="raw", if_exists="replace", index=False, chunksize=10000)
    with engine.connect() as conn:
        n = conn.execute(text(f"SELECT COUNT(*) FROM raw.{table}")).scalar()
    print(f"[OK] raw.{table:<22} {n:>9,} lignes")

print("\nChargement terminé.")