# Demand Forecasting & Inventory Optimization

An end-to-end supply chain project built with **Python**, **PostgreSQL**, and **Power BI**. Using 913,000 daily sales records (10 stores, 50 SKUs), this pipeline trains a leakage-free demand forecasting model and feeds its predictions and error metrics directly into dynamic inventory replenishment policies.

## What This Project Does
1. **Leakage-Free ABC-XYZ Segmentation:** Classifies all 500 store-item pairs strictly on historical training data (`2013–2016`) before model evaluation. Because the underlying dataset has uniform daily volatility across items ($CV \in [0.26, 0.37]$), all 500 pairs fall into the moderate-variability **Y** tier (`A-Y`, `B-Y`, `C-Y`).
2. **Forecasting 2017 Demand:** Trains a **LightGBM** model on post-lag historical data (`2014–2016`) using an exact 52-week seasonal lag (`lag_364`, matching the exact day of the week) and categorical store/item encodings.
3. **ML-Driven Inventory Policies:** Feeds LightGBM's predicted daily demand ($\hat{d}$) and pair-level forecast error ($\text{RMSE}_{\text{forecast}}$) into PostgreSQL to compute **Safety Stock ($SS$)**, **Reorder Points ($ROP$)** across 3, 7, and 14-day lead times, and **Economic Order Quantity ($EOQ$)** at a 95% service level.
4. **Baseline Policy Benchmarking:** Compares the ML + EOQ policy against a naive static stocking policy (30-day fixed order cycle with raw historical demand standard deviation safety stock).

## Model Results (2017 Holdout Year)
| Model | MAPE (%) | WAPE (%) | RMSE |
| :--- | :---: | :---: | :---: |
| Seasonal Naive (Lag-364) | 17.02% | 14.54% | 11.15 |
| Prior-Year 30-Day Moving Avg | 17.26% | 15.52% | 12.17 |
| **LightGBM** | **12.85%** | **10.43%** | **7.96** |

LightGBM cut **WAPE** down to **10.43%** (a **28.3%** error reduction compared to the exact-weekday seasonal baseline), performing consistently across **A-Y** (`10.69%`), **B-Y** (`10.26%`), and **C-Y** (`9.40%`) segments.

## Inventory Optimization Highlights (7-Day Lead Time)
* **Total Forecast Annual Value:** $422.46M (`A-Y`: $337.77M | `B-Y`: $63.41M | `C-Y`: $21.29M)
* **Avg Inventory Reduction vs. Naive Policy:** **67.21%** (`A-Y`: 70.10% | `B-Y`: 63.56% | `C-Y`: 55.41%)
* **Annual Holding Cost Savings:** **$2.56M** (`A-Y`: $2.10M | `B-Y`: $356K | `C-Y`: $106K)
* **Avg Reorder Point (ROP):** 442 units | **Avg Order Quantity (EOQ):** 555 units

## Dashboard Preview
![Power BI Dashboard](assets/dashboard_preview.png)

## Tech Stack & Structure
* **Python (`notebooks/`):**
  * `01_etl_load_postgres.py`: Validates raw sales, generates seeded item cost assumptions, and loads PostgreSQL.
  * `03_demand_forecasting.py`: Computes leakage-free ABC-XYZ classes, trains LightGBM (`lag_364`), evaluates 2017 holdout accuracy, and exports pair-level $\hat{d}$ and $\text{RMSE}_{\text{forecast}}$.
  * `02_run_sql_policies.py`: Executes inventory optimization formulas and baseline comparisons in PostgreSQL.
* **SQL (`sql/`):** `01_schema_and_load.sql` and `02_abc_xyz_and_inventory_policies.sql`.
* **Power BI (`powerbi/`):** `Demand_Forecasting_Dashboard.pbix` interactive report with lead-time slicing (`3, 7, 14` days).

## Quick Start
1. Create a `.env` file in the root directory with `DB_PASSWORD=your_postgres_password`.
2. Install dependencies and run the pipeline:
```bash
pip install -r requirements.txt
python notebooks/01_etl_load_postgres.py
python notebooks/03_demand_forecasting.py
python notebooks/02_run_sql_policies.py