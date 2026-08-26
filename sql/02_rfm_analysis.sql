-- =========================================================================
-- RFM (Recency, Frequency, Monetary) Customer Segmentation
-- Engine: DuckDB (portable to PostgreSQL / BigQuery / Snowflake with minor
-- tweaks noted inline). Source table: fact_orders (one row per order).
-- Note: Olist is mostly a single-purchase marketplace (most customers order
-- once), so Frequency will be heavily skewed to 1 -- this is a real,
-- documented finding, not a bug. See docs/insights.md.
-- =========================================================================

-- STEP 1: Customer-level RFM base metrics
CREATE OR REPLACE TABLE rfm_base AS
SELECT
    customer_unique_id,
    MAX(order_date)                                  AS last_order_date,
    COUNT(DISTINCT order_id)                          AS frequency,
    SUM(order_total_value)                             AS monetary,
    -- Recency measured against the day after the last date in the dataset,
    -- since Olist data has no "today" -- this simulates an analysis-as-of date.
    (SELECT MAX(order_date) FROM fact_orders) - MAX(order_date) AS recency_days
FROM fact_orders
WHERE order_status NOT IN ('canceled', 'unavailable')
GROUP BY customer_unique_id;

-- STEP 2: Score each dimension 1-5 using quintiles (NTILE)
-- Recency: LOWER days = BETTER = higher score  -> invert with 6 - ntile
-- Frequency & Monetary: HIGHER = BETTER = higher score directly
CREATE OR REPLACE TABLE rfm_scored AS
SELECT
    customer_unique_id,
    recency_days,
    frequency,
    monetary,
    6 - NTILE(5) OVER (ORDER BY recency_days ASC)  AS r_score,
    NTILE(5) OVER (ORDER BY frequency ASC)         AS f_score,
    NTILE(5) OVER (ORDER BY monetary ASC)          AS m_score
FROM rfm_base;

-- STEP 3: Combine into RFM segments (standard marketing segment map)
CREATE OR REPLACE TABLE rfm_segments AS
SELECT
    *,
    (r_score + f_score + m_score) AS rfm_total,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3                 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2                 THEN 'New / Recent Customers'
        WHEN r_score >= 3 AND m_score >= 4                 THEN 'Big Spenders'
        WHEN r_score <= 2 AND f_score >= 3                 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2 THEN 'Lost / Churned'
        ELSE 'Needs Attention'
    END AS rfm_segment
FROM rfm_scored;

-- STEP 4: Segment summary for the dashboard KPI cards
SELECT
    rfm_segment,
    COUNT(*)                              AS customers,
    ROUND(AVG(monetary), 2)               AS avg_monetary,
    ROUND(SUM(monetary), 2)               AS total_revenue,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_customers,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS pct_of_revenue
FROM rfm_segments
GROUP BY rfm_segment
ORDER BY total_revenue DESC;
