-- =========================================================================
-- Monthly Cohort Retention Analysis
-- Engine: DuckDB. Groups customers by the month of their FIRST order
-- ("cohort month"), then tracks what % of that cohort placed another
-- order N months later. Standard SaaS/retail cohort retention matrix.
-- =========================================================================

-- STEP 1: First purchase month per customer (cohort assignment)
CREATE OR REPLACE TABLE customer_cohort AS
SELECT
    customer_unique_id,
    MIN(DATE_TRUNC('month', order_purchase_timestamp)) AS cohort_month
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY customer_unique_id;

-- STEP 2: For every order, compute months-since-first-purchase ("period index")
CREATE OR REPLACE TABLE cohort_orders AS
SELECT
    f.customer_unique_id,
    c.cohort_month,
    DATE_TRUNC('month', f.order_purchase_timestamp) AS order_month,
    DATEDIFF('month', c.cohort_month, DATE_TRUNC('month', f.order_purchase_timestamp)) AS period_index
FROM fact_orders f
JOIN customer_cohort c ON f.customer_unique_id = c.customer_unique_id
WHERE f.order_status NOT IN ('canceled', 'unavailable');

-- STEP 3: Cohort size (customers acquired in that month)
CREATE OR REPLACE TABLE cohort_size AS
SELECT cohort_month, COUNT(DISTINCT customer_unique_id) AS num_customers
FROM customer_cohort
GROUP BY cohort_month;

-- STEP 4: Retention matrix -- % of cohort still active at period N
CREATE OR REPLACE TABLE cohort_retention AS
SELECT
    co.cohort_month,
    co.period_index,
    COUNT(DISTINCT co.customer_unique_id)                                   AS active_customers,
    cs.num_customers                                                        AS cohort_size,
    ROUND(100.0 * COUNT(DISTINCT co.customer_unique_id) / cs.num_customers, 2) AS retention_pct
FROM cohort_orders co
JOIN cohort_size cs ON co.cohort_month = cs.cohort_month
GROUP BY co.cohort_month, co.period_index, cs.num_customers
ORDER BY co.cohort_month, co.period_index;

-- STEP 5: Pivoted view for a Power BI matrix visual / heatmap (period 0-6)
SELECT
    cohort_month,
    cohort_size,
    MAX(CASE WHEN period_index = 0 THEN retention_pct END) AS m0,
    MAX(CASE WHEN period_index = 1 THEN retention_pct END) AS m1,
    MAX(CASE WHEN period_index = 2 THEN retention_pct END) AS m2,
    MAX(CASE WHEN period_index = 3 THEN retention_pct END) AS m3,
    MAX(CASE WHEN period_index = 4 THEN retention_pct END) AS m4,
    MAX(CASE WHEN period_index = 5 THEN retention_pct END) AS m5,
    MAX(CASE WHEN period_index = 6 THEN retention_pct END) AS m6
FROM (SELECT cr.*, cs.num_customers AS cohort_size FROM cohort_retention cr
      JOIN cohort_size cs ON cr.cohort_month = cs.cohort_month)
GROUP BY cohort_month, cohort_size
ORDER BY cohort_month;

-- =========================================================================
-- Repeat-purchase / churn proxy (Olist has no subscription, so "churn" is
-- defined as: did NOT order again within 180 days of first order)
-- =========================================================================
CREATE OR REPLACE TABLE customer_repeat_flag AS
SELECT
    c.customer_unique_id,
    c.cohort_month,
    COUNT(DISTINCT f.order_id) AS lifetime_orders,
    CASE WHEN COUNT(DISTINCT f.order_id) > 1 THEN 1 ELSE 0 END AS is_repeat_customer
FROM customer_cohort c
JOIN fact_orders f ON c.customer_unique_id = f.customer_unique_id
WHERE f.order_status NOT IN ('canceled', 'unavailable')
GROUP BY c.customer_unique_id, c.cohort_month;

SELECT
    ROUND(100.0 * AVG(is_repeat_customer), 2) AS pct_repeat_customers,
    ROUND(100.0 * (1 - AVG(is_repeat_customer)), 2) AS pct_one_time_customers,
    COUNT(*) AS total_customers
FROM customer_repeat_flag;
