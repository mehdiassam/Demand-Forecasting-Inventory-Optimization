# Project Charter: Demand Forecasting & Inventory Optimization

## 1. Business Problem
Retail stores face a constant trade-off between stockouts (lost sales) and overstocking (tied-up working capital and holding costs). 
**Core Question:** *How much should we order and when, to minimize inventory holding costs while maintaining a 95% service level?*

## 2. Sub-Questions
1. Which forecasting model minimizes **WAPE** over a 3-month out-of-time test horizon?
2. How are the 500 store-item pairs segmented across an **ABC-XYZ** matrix (revenue value vs. demand volatility)?
3. What are the optimal **Safety Stock**, **Reorder Point (ROP)**, and **Economic Order Quantity (EOQ)** under 3, 7, and 14-day supplier lead times?
4. What is the simulated inventory reduction compared to a naive static stocking policy?

## 3. Dataset & Explicit Assumptions
* **Source:** Kaggle Store Item Demand Forecasting Challenge (`train.csv`: 5 years, 10 stores, 50 items, 913,000 daily records).
* **Simulated Financial Parameters (USD):**
  * **Unit Cost (`unit_cost`):** Deterministic simulated cost per item ($5.00 – $85.00, seeded for reproducibility).
  * **Ordering Cost (`S`):** $50.00 per purchase order.
  * **Annual Holding Cost Rate (`h`):** 20% of unit cost ($H = 0.20 \times \text{unit\_cost}$).
* **Inventory Policy Parameters:**
  * **Target Service Level:** 95% ($Z = 1.65$).
  * **Lead Time Scenarios ($L$):** 3 days (Fast), 7 days (Standard Base Case), 14 days (Slow/Import).

## 4. Analytical Formulas
* **WAPE:** $\frac{\sum |y_t - \hat{y}_t|}{\sum y_t}$
* **Coefficient of Variation (CV):** $\frac{\sigma_{\text{daily}}}{\mu_{\text{daily}}}$
* **Safety Stock (SS):** $Z \times \sigma_d \times \sqrt{L}$
* **Reorder Point (ROP):** $(\hat{d} \times L) + SS$
* **Economic Order Quantity (EOQ):** $\sqrt{\frac{2 \times D \times S}{H}}$