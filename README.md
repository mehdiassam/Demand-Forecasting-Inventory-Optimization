# Demand Forecasting & Inventory Optimization

A retail supply chain project built with **Python**, **PostgreSQL**, and **Power BI**. Using 913,000 daily sales records (10 stores, 50 SKUs), this pipeline trains a leakage-free demand forecasting model and feeds its predictions and error metrics directly into dynamic inventory replenishment policies.

## What This Project Does
1. **Leakage-Free ABC-XYZ Segmentation:** Classifies all 500 store-item pairs strictly on historical training data (`2013-2016`) before model evaluation. Because the underlying dataset has uniform daily volatility across items ($\text{CV} \in [0.26, 0.37]$), all 500 pairs fall into the moderate-variability **Y** tier (`A-Y`, `B-Y`, `C-Y`).
2. **Forecasting 2017 Demand:** Trains a **LightGBM** model on post-lag historical data (`2014-2016`) using an exact 52-week seasonal lag (`lag_364`, matching the exact day of the week) and categorical store/item encodings.
3. **ML-Driven Inventory Policies:** Feeds LightGBM's predicted daily demand ($\hat{d}$) and pair-level forecast error ($\text{RMSE}_{\text{forecast}}$) into PostgreSQL to compute **Safety Stock ($SS$)**, **Reorder Points ($ROP$)** across 3, 7, and 14-day lead times, and **Economic Order Quantity ($EOQ$)** at a 95% service level.
4. **Baseline Policy Benchmarking:** Compares the ML + EOQ policy against a naive static stocking policy (30-day fixed order cycle with raw historical demand standard deviation safety stock).

## Model Results (2017 Holdout Year)
| Model | MAPE (%) | WAPE (%) | RMSE |
| :--- | :---: | :---: | :---: |
| Seasonal Naive (Lag-364) | 17.02% | 14.54% | 11.15 |
| Prior-Year 30-Day Moving Avg | 17.26% | 15.52% | 12.17 |
| **LightGBM** | **13.59%** | **10.43%** | **7.73** |

### LightGBM Accuracy by ABC-XYZ Segment
| Segment | Store-Item Pairs | 2017 Rows | MAPE (%) | WAPE (%) | RMSE |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A-Y** | 299 | 109,135 | 12.69% | 10.03% | 8.33 |
| **B-Y** | 133 | 48,545 | 14.12% | 11.11% | 6.89 |
| **C-Y** | 68 | 24,820 | 16.51% | 12.37% | 6.32 |

## Inventory Optimization Impact (7-Day Lead Time)
| Segment | Pairs | Annual Value ($) | Avg EOQ | Avg ROP (7d) | Avg Inventory Reduction | Annual Holding Savings ($) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **A-Y** | 299 | $12,356,317 | 491 | 449 | 66.85% | $143,925 |
| **B-Y** | 133 | $2,324,528 | 253 | 316 | 66.62% | $31,960 |
| **C-Y** | 68 | $767,981 | 156 | 240 | 66.93% | $11,173 |
| **Total / Overall** | **500** | **$15,448,826** | **382** | **385** | **66.80%** | **$187,058** |

## Power BI Dashboard
![Executive Dashboard](assets/dashboard_preview.png)

The interactive `.pbix` file is included in [`assets/Demand_Forecasting_Dashboard.pbix`](assets/Demand_Forecasting_Dashboard.pbix).

## How to Run Locally
1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
