import os
import pandas as pd
import numpy as np
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DB_USER = "postgres"
DB_PASS = os.getenv("DB_PASSWORD")
if not DB_PASS:
    raise ValueError("DB_PASSWORD not found in .env file!")
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "retail_inventory_db"

# 0. Create database if it does not exist yet
print(f"Checking/Creating database '{DB_NAME}'...")
conn_init = psycopg2.connect(dbname="postgres", user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT)
conn_init.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn_init.cursor()
cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{DB_NAME}';")
if not cur.fetchone():
    cur.execute(f"CREATE DATABASE {DB_NAME};")
    print(f"Database '{DB_NAME}' created successfully.")
else:
    print(f"Database '{DB_NAME}' already exists.")
cur.close()
conn_init.close()

# 1. Load & Validate Raw Dataset
print("Loading data/train.csv...")
df = pd.read_csv("data/train.csv")

print(f"Total rows: {len(df):,}")
print(f"Date range: {df['date'].min()} to {df['date'].max()}")
print(f"Stores: {df['store'].nunique()} | Items: {df['item'].nunique()}")
assert df.isnull().sum().sum() == 0, "Dataset contains null values!"
assert (df["sales"] >= 0).all(), "Dataset contains negative sales!"

df = df.rename(columns={
    "date": "sale_date",
    "store": "store_id",
    "item": "item_id"
})

# 2. Generate Deterministic Simulated Unit Costs (Seed = 42)
np.random.seed(42)
item_stats = df.groupby("item_id")["sales"].mean().reset_index()
normalized_vol = (item_stats["sales"] - item_stats["sales"].min()) / (
    item_stats["sales"].max() - item_stats["sales"].min()
)
base_prices = 85.0 - (normalized_vol * 75.0) + np.random.uniform(-3.0, 3.0, size=len(item_stats))
item_stats["unit_cost_usd"] = np.round(np.clip(base_prices, 5.0, 85.0), 2)
item_stats["ordering_cost_usd"] = 50.00
item_stats["holding_cost_rate"] = 0.2000
item_stats["service_level_z"] = 1.65

assumptions_df = item_stats[["item_id", "unit_cost_usd", "ordering_cost_usd", "holding_cost_rate", "service_level_z"]]

# 3. Connect to retail_inventory_db and Load Tables
engine = create_engine(f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

with engine.begin() as conn:
    with open("sql/01_schema_and_load.sql", "r", encoding="utf-8") as f:
        conn.execute(text(f.read()))

print("Inserting item_assumptions into PostgreSQL...")
assumptions_df.to_sql("item_assumptions", engine, if_exists="append", index=False)

print("Inserting 913,000 rows into raw_sales (please wait ~20-40 seconds)...")
df.to_sql("raw_sales", engine, if_exists="append", index=False, chunksize=50000, method="multi")

print("SUCCESS! All data validated and loaded into PostgreSQL.")