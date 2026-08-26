"""
Olist E-Commerce Data Cleaning Pipeline
=========================================
Reads raw Olist CSVs, cleans/validates them, engineers an order-level
fact table, and writes clean CSVs (Power BI / SQL ready) to data/clean/.

Run:  python3 01_clean_data.py
"""
import pandas as pd
import numpy as np
import os

RAW = "./data/raw"
CLEAN = "./data/clean"
os.makedirs(CLEAN, exist_ok=True)

log = []
def note(msg):
    print(msg)
    log.append(msg)

# ---------------------------------------------------------------------
# 1. LOAD
# ---------------------------------------------------------------------
orders      = pd.read_csv(f"{RAW}/olist_orders_dataset.csv")
items       = pd.read_csv(f"{RAW}/olist_order_items_dataset.csv")
payments    = pd.read_csv(f"{RAW}/olist_order_payments_dataset.csv")
reviews     = pd.read_csv(f"{RAW}/olist_order_reviews_dataset.csv")
customers   = pd.read_csv(f"{RAW}/olist_customers_dataset.csv")
products    = pd.read_csv(f"{RAW}/olist_products_dataset.csv")
sellers     = pd.read_csv(f"{RAW}/olist_sellers_dataset.csv")
cat_trans   = pd.read_csv(f"{RAW}/product_category_name_translation.csv")

note(f"Raw row counts -> orders:{len(orders)} items:{len(items)} payments:{len(payments)} "
     f"reviews:{len(reviews)} customers:{len(customers)} products:{len(products)} sellers:{len(sellers)}")

# ---------------------------------------------------------------------
# 2. CLEAN DATES
# ---------------------------------------------------------------------
date_cols = [
    "order_purchase_timestamp", "order_approved_at",
    "order_delivered_carrier_date", "order_delivered_customer_date",
    "order_estimated_delivery_date"
]
for c in date_cols:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")

# ---------------------------------------------------------------------
# 3. DEDUPE
# ---------------------------------------------------------------------
before = len(orders)
orders = orders.drop_duplicates(subset="order_id")
note(f"Dropped {before - len(orders)} duplicate order rows")

before = len(customers)
customers = customers.drop_duplicates(subset="customer_id")
note(f"Dropped {before - len(customers)} duplicate customer rows")

# ---------------------------------------------------------------------
# 4. SCOPE: keep orders that were actually invoiced (exclude 'unavailable'/'created'
#    edge statuses which have no meaningful revenue), but KEEP canceled orders
#    visible for churn/ops analysis in a separate flag rather than silently dropping.
# ---------------------------------------------------------------------
note(f"Order status breakdown:\n{orders['order_status'].value_counts()}")
orders["is_canceled"] = orders["order_status"].eq("canceled")

# ---------------------------------------------------------------------
# 5. PRODUCTS: translate category to English, fix missing category
# ---------------------------------------------------------------------
products = products.merge(cat_trans, on="product_category_name", how="left")
products["product_category_name_english"] = products["product_category_name_english"].fillna("unknown")
products["product_category_name"] = products["product_category_name"].fillna("unknown")

# ---------------------------------------------------------------------
# 6. ORDER ITEMS: build order-level revenue (price + freight), drop bad rows
# ---------------------------------------------------------------------
before = len(items)
items = items.dropna(subset=["order_id", "product_id", "price"])
items = items[(items["price"] > 0)]
note(f"Dropped {before - len(items)} order_item rows with missing/zero price")

order_value = (
    items.groupby("order_id")
    .agg(item_count=("order_item_id", "count"),
         product_revenue=("price", "sum"),
         freight_value=("freight_value", "sum"))
    .reset_index()
)
order_value["order_total_value"] = order_value["product_revenue"] + order_value["freight_value"]

# ---------------------------------------------------------------------
# 7. PAYMENTS: aggregate to order level (orders can have multiple payment rows)
# ---------------------------------------------------------------------
pay_agg = (
    payments.groupby("order_id")
    .agg(payment_value=("payment_value", "sum"),
         installments_max=("payment_installments", "max"),
         payment_type=("payment_type", lambda x: x.value_counts().idxmax()))
    .reset_index()
)

# ---------------------------------------------------------------------
# 8. REVIEWS: one review score per order (take latest if duplicated)
# ---------------------------------------------------------------------
reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"], errors="coerce")
review_agg = (
    reviews.sort_values("review_creation_date")
    .drop_duplicates(subset="order_id", keep="last")[["order_id", "review_score"]]
)

# ---------------------------------------------------------------------
# 9. BUILD FACT TABLE: one row per order
# ---------------------------------------------------------------------
fact = orders.merge(customers, on="customer_id", how="left")
fact = fact.merge(order_value, on="order_id", how="inner")   # inner: must have >=1 item
fact = fact.merge(pay_agg, on="order_id", how="left")
fact = fact.merge(review_agg, on="order_id", how="left")

# Keep only orders with a valid purchase timestamp (needed for all time-series/cohort work)
before = len(fact)
fact = fact.dropna(subset=["order_purchase_timestamp"])
note(f"Dropped {before - len(fact)} orders with no purchase timestamp")

# Delivery time (days) -- useful ops KPI, NaN for undelivered orders (kept, not dropped)
fact["delivery_days"] = (fact["order_delivered_customer_date"] - fact["order_purchase_timestamp"]).dt.days
fact["delivery_delay_days"] = (fact["order_delivered_customer_date"] - fact["order_estimated_delivery_date"]).dt.days

# Calendar helpers
fact["order_year"] = fact["order_purchase_timestamp"].dt.year
fact["order_month"] = fact["order_purchase_timestamp"].dt.to_period("M").astype(str)
fact["order_date"] = fact["order_purchase_timestamp"].dt.date

# ---------------------------------------------------------------------
# 10. LINE-ITEM TABLE with product category (for "top products" analysis)
# ---------------------------------------------------------------------
items_full = items.merge(products[["product_id", "product_category_name_english"]], on="product_id", how="left")
items_full["product_category_name_english"] = items_full["product_category_name_english"].fillna("unknown")
items_full = items_full.merge(orders[["order_id", "order_purchase_timestamp", "order_status", "customer_id"]], on="order_id", how="left")
items_full = items_full.dropna(subset=["order_purchase_timestamp"])
items_full["order_month"] = pd.to_datetime(items_full["order_purchase_timestamp"]).dt.to_period("M").astype(str)

# ---------------------------------------------------------------------
# 11. Outlier flags (documented, NOT silently removed) -- analysts should see these
# ---------------------------------------------------------------------
p99 = fact["order_total_value"].quantile(0.99)
fact["is_value_outlier"] = fact["order_total_value"] > p99
note(f"order_total_value 99th percentile = {p99:.2f}; {fact['is_value_outlier'].sum()} orders flagged as outliers (kept, flagged not deleted)")

# ---------------------------------------------------------------------
# 12. WRITE CLEAN OUTPUTS
# ---------------------------------------------------------------------
fact_cols = [
    "order_id", "customer_id", "customer_unique_id", "customer_city", "customer_state",
    "order_status", "is_canceled", "order_purchase_timestamp", "order_date", "order_month", "order_year",
    "order_delivered_customer_date", "order_estimated_delivery_date",
    "delivery_days", "delivery_delay_days",
    "item_count", "product_revenue", "freight_value", "order_total_value", "is_value_outlier",
    "payment_value", "installments_max", "payment_type", "review_score"
]
fact[fact_cols].to_csv(f"{CLEAN}/fact_orders.csv", index=False)

items_full_cols = [
    "order_id", "customer_id", "product_id", "seller_id", "product_category_name_english",
    "price", "freight_value", "order_purchase_timestamp", "order_month", "order_status"
]
items_full[items_full_cols].to_csv(f"{CLEAN}/fact_order_items.csv", index=False)

customers.to_csv(f"{CLEAN}/dim_customers.csv", index=False)
products.to_csv(f"{CLEAN}/dim_products.csv", index=False)
sellers.to_csv(f"{CLEAN}/dim_sellers.csv", index=False)

note(f"\nFinal fact_orders: {len(fact)} rows, {fact['customer_unique_id'].nunique()} unique customers")
note(f"Date range: {fact['order_purchase_timestamp'].min()} to {fact['order_purchase_timestamp'].max()}")

with open(f"{CLEAN}/cleaning_log.txt", "w") as f:
    f.write("\n".join(log))

print("\nDone. Clean files written to", CLEAN)
