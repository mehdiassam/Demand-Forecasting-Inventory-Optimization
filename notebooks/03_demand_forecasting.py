import os
import pandas as pd
import numpy as np
import lightgbm as lgb
from sqlalchemy import create_engine
from sklearn.metrics import mean_absolute_percentage_error, root_mean_squared_error
from dotenv import load_dotenv

load_dotenv()

DB_PASS = os.getenv("DB_PASSWORD")
if not DB_PASS:
    raise ValueError("DB_PASSWORD not found in .env file!")

engine = create_engine(f"postgresql+psycopg2://postgres:{DB_PASS}@localhost:5432/retail_inventory_db")

def calc_wape(y_true, y_pred):
    return (np.sum(np.abs(y_true - y_pred)) / np.sum(y_true)) * 100

print("Loading sales data from PostgreSQL...")
df = pd.read_sql("SELECT sale_date, store_id, item_id, sales FROM raw_sales ORDER BY store_id, item_id, sale_date;", engine)
df["sale_date"] = pd.to_datetime(df["sale_date"])

df["year"] = df["sale_date"].dt.year
df["month"] = df["sale_date"].dt.month
df["day"] = df["sale_date"].dt.day
df["day_of_week"] = df["sale_date"].dt.day_of_week
df["day_of_year"] = df["sale_date"].dt.day_of_year

# 1. Leakage-Free ABC-XYZ Segmentation computed strictly on Training Period (2013-2016)
train_raw = df[df["year"] < 2017].copy()
item_costs = pd.read_sql("SELECT item_id, unit_cost_usd FROM item_assumptions;", engine)

seg_base = train_raw.groupby(["store_id", "item_id"]).agg(
    avg_daily_train=("sales", "mean"),
    std_daily_train=("sales", "std"),
    annual_demand_train=("sales", lambda x: x.sum() / 4.0)
).reset_index()

seg_base = seg_base.merge(item_costs, on="item_id", how="left")
seg_base["annual_value_train"] = seg_base["annual_demand_train"] * seg_base["unit_cost_usd"]
seg_base["cv"] = seg_base["std_daily_train"] / seg_base["avg_daily_train"].replace(0, np.nan)

seg_base = seg_base.sort_values("annual_value_train", ascending=False).reset_index(drop=True)
seg_base["cum_pct"] = seg_base["annual_value_train"].cumsum() / seg_base["annual_value_train"].sum()

seg_base["abc_class"] = np.where(seg_base["cum_pct"] <= 0.80, "A", np.where(seg_base["cum_pct"] <= 0.95, "B", "C"))
seg_base["xyz_class"] = np.where(seg_base["cv"] <= 0.25, "X", np.where(seg_base["cv"] <= 0.50, "Y", "Z"))
seg_base["segment"] = seg_base["abc_class"] + "-" + seg_base["xyz_class"]

# 2. Exact 52-Week Seasonal Lag (lag_364 = same day of week)
df["lag_364"] = df.groupby(["store_id", "item_id"])["sales"].shift(364)
df["rolling_mean_364_7"] = df.groupby(["store_id", "item_id"])["lag_364"].transform(lambda x: x.rolling(7, min_periods=1).mean())
df["rolling_mean_364_30"] = df.groupby(["store_id", "item_id"])["lag_364"].transform(lambda x: x.rolling(30, min_periods=1).mean())

model_df = df.dropna(subset=["lag_364"]).copy()

# Categorical types for LightGBM
for col in ["store_id", "item_id"]:
    model_df[col] = model_df[col].astype("category")

train = model_df[model_df["year"] < 2017]
test = model_df[model_df["year"] == 2017].copy()

features = ["store_id", "item_id", "month", "day", "day_of_week", "day_of_year", "lag_364", "rolling_mean_364_7", "rolling_mean_364_30"]

print("Training LightGBM model on 2014-2016 (post-lag window)...")
lgb_model = lgb.LGBMRegressor(
    n_estimators=300,
    learning_rate=0.05,
    num_leaves=31,
    random_state=42,
    n_jobs=-1,
    verbose=-1
)
lgb_model.fit(train[features], train["sales"])

test["pred_naive_seasonal"] = test["lag_364"]
test["pred_moving_avg"] = test["rolling_mean_364_30"].round(1)
test["pred_lgbm"] = np.clip(lgb_model.predict(test[features]), 0, None).round(1)

# Convert categoricals back to int for SQL joins and export
test["store_id"] = test["store_id"].astype(int)
test["item_id"] = test["item_id"].astype(int)

results = []
for name, col in [
    ("Seasonal Naive (Lag-364)", "pred_naive_seasonal"),
    ("Prior-Year 30-Day Moving Avg", "pred_moving_avg"),
    ("LightGBM", "pred_lgbm")
]:
    mape = mean_absolute_percentage_error(test["sales"].replace(0, np.nan).dropna(), test.loc[test["sales"] > 0, col]) * 100
    wape = calc_wape(test["sales"], test[col])
    rmse = root_mean_squared_error(test["sales"], test[col])
    results.append({"Model": name, "MAPE (%)": round(mape, 2), "WAPE (%)": round(wape, 2), "RMSE": round(rmse, 2)})

eval_df = pd.DataFrame(results)
print("\n2017 Overall Forecast Evaluation:")
print(eval_df.to_string(index=False))

test = test.merge(seg_base[["store_id", "item_id", "segment", "abc_class", "xyz_class"]], on=["store_id", "item_id"], how="left")

seg_results = []
for seg, grp in test.groupby("segment"):
    valid_mape = grp[grp["sales"] > 0]
    mape = mean_absolute_percentage_error(valid_mape["sales"], valid_mape["pred_lgbm"]) * 100
    wape = calc_wape(grp["sales"], grp["pred_lgbm"])
    rmse = root_mean_squared_error(grp["sales"], grp["pred_lgbm"])
    seg_results.append({
        "Segment": seg,
        "Rows": len(grp),
        "LightGBM MAPE (%)": round(mape, 2),
        "LightGBM WAPE (%)": round(wape, 2),
        "LightGBM RMSE": round(rmse, 2)
    })

seg_eval_df = pd.DataFrame(seg_results).sort_values("Segment")
print("\nLightGBM Accuracy by ABC-XYZ Segment:")
print(seg_eval_df.to_string(index=False))

# 3. Pair-level Forecast Summary (d_hat and RMSE) to feed Inventory Policies
pair_forecast_stats = test.groupby(["store_id", "item_id"]).apply(
    lambda g: pd.Series({
        "forecast_daily_demand": round(g["pred_lgbm"].mean(), 2),
        "forecast_annual_demand": round(g["pred_lgbm"].sum(), 2),
        "forecast_rmse": round(root_mean_squared_error(g["sales"], g["pred_lgbm"]), 2)
    }),
    include_groups=False
).reset_index()

pair_forecast_stats = pair_forecast_stats.merge(
    seg_base[["store_id", "item_id", "abc_class", "xyz_class", "segment", "cv", "std_daily_train"]],
    on=["store_id", "item_id"],
    how="left"
)

print("\nSaving forecast outputs and pair-level error metrics to PostgreSQL...")
eval_df.to_sql("model_evaluation_summary", engine, if_exists="replace", index=False)
seg_eval_df.to_sql("segment_forecast_accuracy", engine, if_exists="replace", index=False)
pair_forecast_stats.to_sql("pair_forecast_summary", engine, if_exists="replace", index=False)

out_cols = ["sale_date", "store_id", "item_id", "segment", "sales", "pred_naive_seasonal", "pred_moving_avg", "pred_lgbm"]
test[out_cols].to_sql("forecast_results_2017", engine, if_exists="replace", index=False, chunksize=50000, method="multi")

print("Done! All metrics, segment evaluations, and pair-level forecast stats saved.")