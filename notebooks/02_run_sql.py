"""
Runs the RFM and Cohort SQL scripts against the cleaned Olist data using
DuckDB, and exports every result set as CSV into data/clean/ for the
dashboard / Power BI import.
"""
import duckdb
import pandas as pd
import re
import os

CLEAN = "./data/clean"
SQL_DIR = "./sql"
OUT = "./data/clean"

con = duckdb.connect(database=":memory:")

# Register clean CSVs as DuckDB tables
con.execute(f"CREATE TABLE fact_orders AS SELECT * FROM read_csv_auto('{CLEAN}/fact_orders.csv')")
con.execute(f"CREATE TABLE fact_order_items AS SELECT * FROM read_csv_auto('{CLEAN}/fact_order_items.csv')")
con.execute(f"CREATE TABLE dim_customers AS SELECT * FROM read_csv_auto('{CLEAN}/dim_customers.csv')")
con.execute(f"CREATE TABLE dim_products AS SELECT * FROM read_csv_auto('{CLEAN}/dim_products.csv')")

def run_sql_file(path):
    """Split a .sql file into statements and execute in order. Return the
    result of every SELECT-that-returns-rows (skip CREATE TABLE statements)."""
    with open(path) as f:
        content = f.read()
    # Strip comments, split on ';'
    statements = [s.strip() for s in content.split(";") if s.strip()]
    results = []
    for stmt in statements:
        clean_stmt = "\n".join(l for l in stmt.split("\n") if not l.strip().startswith("--"))
        if not clean_stmt.strip():
            continue
        res = con.execute(clean_stmt)
        if clean_stmt.strip().upper().startswith("SELECT"):
            results.append(res.df())
    return results

print("Running RFM analysis...")
rfm_results = run_sql_file(f"{SQL_DIR}/02_rfm_analysis.sql")
rfm_segment_summary = rfm_results[-1]
rfm_customers = con.execute("SELECT * FROM rfm_segments").df()
rfm_segment_summary.to_csv(f"{OUT}/rfm_segment_summary.csv", index=False)
rfm_customers.to_csv(f"{OUT}/rfm_customers.csv", index=False)
print(rfm_segment_summary)

print("\nRunning cohort analysis...")
cohort_results = run_sql_file(f"{SQL_DIR}/03_cohort_analysis.sql")
cohort_pivot = cohort_results[0]
repeat_stats = cohort_results[1]
cohort_long = con.execute("SELECT * FROM cohort_retention").df()
cohort_pivot.to_csv(f"{OUT}/cohort_retention_matrix.csv", index=False)
cohort_long.to_csv(f"{OUT}/cohort_retention_long.csv", index=False)
repeat_stats.to_csv(f"{OUT}/repeat_customer_stats.csv", index=False)
print(cohort_pivot.head(10))
print(repeat_stats)

# ---------------------------------------------------------------------
# Extra aggregates for the dashboard: monthly revenue trend, top products,
# top categories, order status funnel, payment method mix, review scores
# ---------------------------------------------------------------------
print("\nBuilding dashboard aggregate tables...")

monthly_revenue = con.execute("""
    SELECT order_month,
           SUM(order_total_value) AS revenue,
           COUNT(DISTINCT order_id) AS orders,
           COUNT(DISTINCT customer_unique_id) AS customers,
           ROUND(SUM(order_total_value) / COUNT(DISTINCT order_id), 2) AS aov
    FROM fact_orders
    WHERE order_status NOT IN ('canceled','unavailable')
    GROUP BY order_month
    ORDER BY order_month
""").df()
monthly_revenue.to_csv(f"{OUT}/monthly_revenue_trend.csv", index=False)

top_categories = con.execute("""
    SELECT product_category_name_english AS category,
           SUM(price) AS revenue,
           COUNT(DISTINCT order_id) AS orders,
           COUNT(*) AS units_sold
    FROM fact_order_items
    WHERE order_status NOT IN ('canceled','unavailable')
    GROUP BY category
    ORDER BY revenue DESC
    LIMIT 15
""").df()
top_categories.to_csv(f"{OUT}/top_categories.csv", index=False)

state_revenue = con.execute("""
    SELECT customer_state AS state, SUM(order_total_value) AS revenue,
           COUNT(DISTINCT order_id) AS orders
    FROM fact_orders
    WHERE order_status NOT IN ('canceled','unavailable')
    GROUP BY state ORDER BY revenue DESC
""").df()
state_revenue.to_csv(f"{OUT}/revenue_by_state.csv", index=False)

payment_mix = con.execute("""
    SELECT payment_type, COUNT(*) AS orders, SUM(payment_value) AS revenue,
           ROUND(AVG(installments_max),1) AS avg_installments
    FROM fact_orders
    WHERE order_status NOT IN ('canceled','unavailable') AND payment_type IS NOT NULL
    GROUP BY payment_type ORDER BY revenue DESC
""").df()
payment_mix.to_csv(f"{OUT}/payment_mix.csv", index=False)

review_delivery = con.execute("""
    SELECT review_score,
           COUNT(*) AS orders,
           ROUND(AVG(delivery_days),1) AS avg_delivery_days,
           ROUND(AVG(delivery_delay_days),1) AS avg_delay_vs_estimate
    FROM fact_orders
    WHERE review_score IS NOT NULL
    GROUP BY review_score ORDER BY review_score
""").df()
review_delivery.to_csv(f"{OUT}/review_vs_delivery.csv", index=False)

kpi_summary = con.execute("""
    SELECT
      COUNT(DISTINCT order_id) AS total_orders,
      COUNT(DISTINCT customer_unique_id) AS total_customers,
      ROUND(SUM(order_total_value),2) AS total_revenue,
      ROUND(AVG(order_total_value),2) AS aov,
      ROUND(AVG(review_score),2) AS avg_review_score,
      ROUND(AVG(delivery_days),1) AS avg_delivery_days,
      ROUND(100.0*SUM(CASE WHEN is_canceled THEN 1 ELSE 0 END)/COUNT(*),2) AS cancellation_rate_pct
    FROM fact_orders
""").df()
kpi_summary.to_csv(f"{OUT}/kpi_summary.csv", index=False)

print("\nAll aggregate CSVs written to", OUT)
print(os.listdir(OUT))
