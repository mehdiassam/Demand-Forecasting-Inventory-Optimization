-- 1. Raw Daily Sales Table (913,000 rows from Kaggle train.csv)
DROP TABLE IF EXISTS raw_sales CASCADE;
CREATE TABLE raw_sales (
    sale_date DATE NOT NULL,
    store_id INT NOT NULL,
    item_id INT NOT NULL,
    sales INT NOT NULL,
    PRIMARY KEY (sale_date, store_id, item_id)
);

-- 2. Simulated Item Cost & Service Level Assumptions Table (50 items)
DROP TABLE IF EXISTS item_assumptions CASCADE;
CREATE TABLE item_assumptions (
    item_id INT PRIMARY KEY,
    unit_cost_usd NUMERIC(10, 2) NOT NULL,
    ordering_cost_usd NUMERIC(10, 2) NOT NULL DEFAULT 50.00,
    holding_cost_rate NUMERIC(5, 4) NOT NULL DEFAULT 0.2000,
    service_level_z NUMERIC(5, 2) NOT NULL DEFAULT 1.65
);

-- 3. Indexes for Fast Time-Series & Store-Item Queries
CREATE INDEX idx_raw_sales_store_item ON raw_sales(store_id, item_id);
CREATE INDEX idx_raw_sales_date ON raw_sales(sale_date);