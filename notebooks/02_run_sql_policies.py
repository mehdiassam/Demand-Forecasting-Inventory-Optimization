import os
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

DB_PASS = os.getenv("DB_PASSWORD")
if not DB_PASS:
    raise ValueError("DB_PASSWORD not found in .env file!")

engine = create_engine(f"postgresql+psycopg2://postgres:{DB_PASS}@localhost:5432/retail_inventory_db")

with open("sql/02_abc_xyz_and_inventory_policies.sql", "r", encoding="utf-8") as f:
    sql_script = f.read()

with engine.begin() as conn:
    for stmt in sql_script.split(";"):
        if stmt.strip():
            conn.exec_driver_sql(stmt)

query = """
SELECT
    segment,
    COUNT(*) AS pairs,
    ROUND(SUM(annual_value), 0) AS total_annual_value,
    ROUND(AVG(eoq_units), 0) AS avg_eoq,
    ROUND(AVG(rop_units), 0) AS avg_rop_7d,
    ROUND(AVG(inventory_reduction_pct), 2) AS avg_inv_reduction_pct,
    ROUND(SUM(annual_holding_savings_usd), 0) AS total_holding_savings_usd
FROM inventory_optimization_summary
WHERE lead_time_days = 7
GROUP BY segment
ORDER BY segment;
"""

summary_df = pd.read_sql(query, engine)
print("\nInventory Optimization Summary (7-Day Lead Time):")
print(summary_df.to_string(index=False))