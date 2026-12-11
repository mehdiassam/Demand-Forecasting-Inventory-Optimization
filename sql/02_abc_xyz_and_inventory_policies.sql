DROP TABLE IF EXISTS inventory_optimization_summary CASCADE;

CREATE TABLE inventory_optimization_summary AS
WITH base_metrics AS (
    SELECT
        p.store_id,
        p.item_id,
        p.abc_class,
        p.xyz_class,
        p.segment,
        ROUND(p.cv::numeric, 4) AS cv,
        ROUND(p.std_daily_train::numeric, 2) AS raw_std_daily_demand,
        ROUND(p.forecast_daily_demand::numeric, 2) AS forecast_daily_demand,
        ROUND(p.forecast_rmse::numeric, 2) AS forecast_rmse,
        ROUND(p.forecast_annual_demand::numeric, 2) AS annual_demand,
        a.unit_cost_usd,
        a.ordering_cost_usd,
        (a.unit_cost_usd * a.holding_cost_rate) AS annual_holding_cost,
        a.service_level_z,
        ROUND((p.forecast_annual_demand * a.unit_cost_usd)::numeric, 2) AS annual_value
    FROM pair_forecast_summary p
    JOIN item_assumptions a ON p.item_id = a.item_id
),
lead_times AS (
    SELECT unnest(ARRAY[3, 7, 14]) AS lead_time_days
),
policy_calc AS (
    SELECT
        b.*,
        lt.lead_time_days,
        -- Optimized ML + EOQ Policy (using forecast d_hat and forecast RMSE)
        ROUND(SQRT((2.0 * b.annual_demand * b.ordering_cost_usd) / b.annual_holding_cost)::numeric, 0) AS eoq_units,
        ROUND((b.service_level_z * b.forecast_rmse * SQRT(lt.lead_time_days))::numeric, 0) AS ss_units,
        ROUND(((b.forecast_daily_demand * lt.lead_time_days) + (b.service_level_z * b.forecast_rmse * SQRT(lt.lead_time_days)))::numeric, 0) AS rop_units,
        -- Naive Static Policy Baseline (30-day fixed order cycle + raw demand std dev safety stock)
        ROUND((b.forecast_daily_demand * 30.0)::numeric, 0) AS naive_order_qty,
        ROUND((b.service_level_z * b.raw_std_daily_demand * SQRT(lt.lead_time_days))::numeric, 0) AS naive_ss_units
    FROM base_metrics b
    CROSS JOIN lead_times lt
)
SELECT
    store_id,
    item_id,
    lead_time_days,
    abc_class,
    xyz_class,
    segment,
    unit_cost_usd,
    forecast_daily_demand,
    forecast_rmse,
    raw_std_daily_demand,
    cv,
    annual_demand,
    annual_value,
    eoq_units,
    ss_units,
    rop_units,
    -- Average Cycle + Safety Stock Comparison (Sub-question 4)
    ROUND(((eoq_units / 2.0) + ss_units)::numeric, 2) AS avg_inventory_optimized,
    ROUND(((naive_order_qty / 2.0) + naive_ss_units)::numeric, 2) AS avg_inventory_naive,
    ROUND(((((naive_order_qty / 2.0) + naive_ss_units) - ((eoq_units / 2.0) + ss_units)) / NULLIF(((naive_order_qty / 2.0) + naive_ss_units), 0) * 100.0)::numeric, 2) AS inventory_reduction_pct,
    ROUND(((((naive_order_qty / 2.0) + naive_ss_units) - ((eoq_units / 2.0) + ss_units)) * annual_holding_cost)::numeric, 2) AS annual_holding_savings_usd
FROM policy_calc
ORDER BY lead_time_days, annual_value DESC;