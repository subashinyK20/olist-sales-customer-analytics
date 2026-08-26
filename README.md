# Olist Sales & Customer Analytics

📊 Power BI Dashboard&nbsp;&nbsp;|&nbsp;&nbsp;🐍 Python&nbsp;&nbsp;|&nbsp;&nbsp;🗄️ SQL / DuckDB&nbsp;&nbsp;|&nbsp;&nbsp;📈 Data Analytics

An end-to-end analytics project on the **Olist Brazilian e-commerce marketplace** — covering revenue performance, RFM customer segmentation, and cohort retention across **98.6K orders** and **95.4K customers** (Sept 2016 – Sept 2018).

The pipeline moves raw multi-table transactional data through Python for cleaning, SQL (DuckDB) for modeling and aggregation, and into an interactive dashboard for exploration and storytelling.

![Dashboard Preview](dashboard/preview.jpeg)


---

## Project Overview

Olist is a Brazilian e-commerce marketplace that connects small businesses to customers across multiple online channels. This project analyzes ~2 years of Olist's public order data to answer core commercial questions around **revenue growth, customer loyalty, and delivery performance**, and packages the findings into a single interactive dashboard.

The goal isn't just to report numbers — each dashboard panel pairs a metric with an **insight and a recommended action**, so the analysis reads like something an analyst would hand to a stakeholder, not just a set of charts.

---

## Business Questions

- Is the business growing, and is that growth accelerating or flattening out?
- Who are our most valuable customers, and who is at risk of churning?
- Does Olist behave like a repeat-purchase retail business, or a one-time-purchase marketplace?
- Which product categories and states drive the most revenue?
- How does delivery speed affect customer satisfaction (review scores)?
- What payment methods do customers prefer, and does that affect order value?

---

## Key KPIs

| Metric | Value |
|---|---|
| Total Revenue | R$15.84M (98,666 orders) |
| Unique Customers | 95,420 |
| Average Order Value | R$160.58 |
| Repeat Purchase Rate | 3.04% |
| Average Review Score | 4.09 / 5 (12.1 day avg. delivery) |
| Cancellation Rate | 0.47% |

---

## Key Insights

**1. Growth has plateaued, not stalled.**
Revenue grew ~40x from launch (Sep 2016) to a Nov 2017 Black Friday peak (R$1.17M), then leveled off to a steady R$1.0M–1.15M/month through mid-2018. The business has moved from a hyper-growth phase into a maturity phase — growth is now flat rather than exponential.
→ *Recommendation: shift budget from pure acquisition toward retention and AOV levers (bundling, cross-sell, loyalty), since new-customer growth alone is no longer driving revenue up.*

**2. Olist is a one-time-purchase marketplace, not a repeat-retail business.**
Only 3.04% of customers ever place a second order, and cohort retention collapses to single digits by month 1 for nearly every acquisition cohort.
→ *Recommendation: launch a structured post-purchase win-back flow (email/SMS at day 30/60/90 with a targeted discount or replenishment nudge) and measure whether it improves month-1 retention across subsequent cohorts.*

**3. "At Risk" customers are the largest RFM segment by both size and historical value.**
At-risk customers make up 38.7% of the customer base and account for 38.6% of historical revenue (R$6.08M) — on par with the "New/Recent" segment.
→ *Recommendation: prioritize this segment for a targeted reactivation campaign before they fully churn into the "Lost" bucket.*

**4. Delivery speed is strongly associated with review score.**
1-star orders take ~21 days to deliver on average, versus ~10 days for 5-star orders — more than double. Delivery speed appears to matter more to satisfaction than price or promotions.
→ *Recommendation: prioritize logistics/carrier SLA improvements on the slowest-delivering routes and sellers; this is likely a bigger lever on review scores (and therefore repeat purchase intent) than marketing or pricing changes.*

**5. Revenue is concentrated geographically and by category.**
São Paulo (SP) alone accounts for roughly a third of total revenue by state, and the top categories — *health & beauty*, *watches/gifts*, and *bed, bath & table* — dominate the product mix. Credit card is by far the preferred payment method (78.5% of revenue), followed by boleto (18%).

---

## Analysis Covered

- **Revenue & order trend analysis** — monthly gross merchandise revenue and order volume, growth-phase identification
- **RFM segmentation** — Recency / Frequency / Monetary quintile scoring to bucket customers into Champions, Loyal, At Risk, Needs Attention, New/Recent, and Lost/Churned
- **Cohort retention analysis** — month-over-month repeat purchase behavior by acquisition cohort (M0–M6+)
- **Delivery performance vs. satisfaction** — average delivery days by review star rating
- **Product & geographic breakdowns** — top product categories and revenue by Brazilian state
- **Payment method mix** — share of revenue by payment type (credit card, boleto, voucher, debit card)

---

## Data Pipeline

```
Python (pandas)  →  Clean Data  →  SQL (DuckDB)  →  Dashboard
   ingestion,          validated       modeling,        Power BI
   cleaning,           CSVs/tables     aggregation,      visualization
   merging tables                      RFM & cohort
                                       queries
```

1. **Python (pandas)** — load the raw Olist CSVs (orders, customers, order items, payments, reviews, products), handle missing values, fix data types, and join the relevant tables into analysis-ready datasets.
2. **SQL (DuckDB)** — run the cleaned data through SQL for aggregation, RFM scoring, and cohort retention calculations, keeping the heavy lifting reproducible and query-based rather than done ad hoc in the notebook.
3. **Dashboard (Power BI)** — connect to the modeled output to build the interactive Sales & Customer Analytics dashboard shown above.

---

## Project Structure

```
olist-sales-customer-analytics/
│
├── data/
│   └── clean/          # Cleaned, analysis-ready datasets output by the Python pipeline
│
├── notebooks/           # Python scripts for data cleaning and data preparation
│
├── sql/                 # DuckDB / SQL scripts for aggregation, RFM, and cohort queries
│
├── dashboard/            # Power BI dashboard file(s) and exported visuals
│
├── .gitignore
└── README.md
```

---

## Tools & Technologies

- **Python** (pandas, numpy) — data cleaning and preprocessing
- **SQL / DuckDB** — in-process SQL engine for querying and transforming the cleaned data
- **Power BI** — interactive dashboard and visualization layer

---

## Dashboard

Everything lives on a **single dashboard view**, combining sales performance, customer segmentation, and retention/delivery analysis in one screen:

- KPI summary bar — revenue, customers, AOV, repeat purchase rate, review score, cancellation rate
- Monthly revenue trend with growth-phase annotations
- Customer RFM segments
- Top 10 product categories by revenue
- Revenue by state
- Payment method mix
- Monthly cohort retention heatmap (M0–M6+)
- Review score vs. delivery speed

Each panel includes an **Insight → Recommendation** callout translating the chart into a concrete next step.

---

## How to Use

1. **Clone the repo**
   ```bash
   git clone https://github.com/subashinyK20/olist-sales-customer-analytics.git
   cd olist-sales-customer-analytics
   ```
2. **Open the Power BI dashboard**
   Open the .pbix file inside the dashboard/ folder using Power BI Desktop.
3. **Explore the project files**
   - data/clean/ — contains the cleaned, analysis-ready datasets.
   - notebooks/ — contains the Python data-processing scripts.
   - sql/ — contains the SQL analysis scripts.

---

## Dataset

This project uses the **[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)**, available on Kaggle. It contains ~100K orders made at Olist Store between 2016 and 2018 across multiple marketplaces in Brazil, including order status, price, payment, freight performance, customer location, product attributes, and customer-written reviews.

*Data is used for educational/portfolio purposes only, in accordance with the dataset's public license.*
