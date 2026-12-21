# Olist E-Commerce Analysis: SQL, AI Review Tagging and a Power BI Dashboard with Row-Level Security

An end-to-end analysis of approximately 100,000 orders from Olist, a Brazilian online marketplace. The project goes from raw CSVs to a secured Power BI dashboard:

**data quality checks → SQL business analysis → AI tagging of 40,668 Portuguese reviews → star-schema model → Power BI dashboard with row-level security**

![Sales overview](Images/page1_sales_overview.png)

![Delivery and customer experience](Images/page2_delivery_experience.png)

---

## Key findings

**1. Late deliveries cost about two review stars.**
On-time orders average **4.29** stars; late orders average **2.27**. With 6.8% of delivered orders arriving late, delivery reliability is the biggest influencer on customer satisfaction.

**2. The Northeast has the worst delivery experience.**
Northeast orders are late **12.8%** of the time (nearly double the national rate of **6.8%**) and take **20.0 days** to arrive on average, compared with **12.5 days** nationally. Average review scores in the Northeast region are lower (3.97 vs. 4.16).

**3. Distance from sellers drives the gap.**
**76–85%** of every region's orders ship from sellers in the Southeast. The South gets 76% of its orders from the Southeast too, but it is located next door and has a 5.9% late rate. The Northeast is over 2,000 km away from the Southeast region. Only **4.8%** of Northeast orders come from local sellers.

**4. The regions with the worst delivery have the highest-value customers.**
Revenue per customer is **R$187.65** in the North and **R$169.84** in the Northeast, compared with **R$135.09** in the Southeast. Northeast orders lean toward higher-ticket categories like computers and telephone technology.

**5. Customers' own words confirm it.**
In AI-tagged Northeast reviews, `delivery_delay` rises from #8 nationally to #5, and `not_received` climbs too. Two independent sources (delivery dates and what customers wrote) tell the same story.

**6. Peak season strains delivery.**
November 2017 (Black Friday) was the highest month: **7,289 orders** and **R$987,765** in revenue. The Nov 17 late rate jumped to **12.4%**.

**7. Almost every customer buys once.**
Only **3.0%** of customers (2,789 of 93,104) ordered more than once in the 20-month window, so growth depends on acquisition.

### Recommendations
- **Recruit local sellers in the Northeast and North** to shorten delivery distances in the regions with the highest-value customers.
- **Plan logistics capacity (or longer delivery promises) ahead of peak season.**
- **Send review requests after confirmed delivery.** 72.6% of reviews tagged "not received" were on orders that were later delivered, which suggests customers were asked to review before their package arrived.
- **Retention campaigns:** with a 3% repeat rate, even small gains in repeat purchases would add orders with little to no additional acquisition spending.

---

## Project workflow

| Phase | What | Where |
|---|---|---|
| 1. Load | 9 CSVs into SQLite | `load_data.py` |
| 2. Data quality | Grain checks, missing values, translation gaps, data window | `notebooks/01_data_quality.ipynb` |
| 3. SQL analysis | 7 business questions using multi-table joins, CTEs and window functions | `notebooks/02_analysis.ipynb` |
| 4. AI review tagging | Claude tags Portuguese reviews with sentiment and topics; results validated against facts | `tag_prompt.py`, `tag_submit.py`, `tag_collect.py`, `notebooks/03_review_tagging.ipynb` |
| 5. Star schema | Dimension and fact tables built in SQL, exported for Power BI | `build_model.py` |
| 6. Power BI | Relationships, date table, DAX measures, two report pages, row-level security | `powerbi/Olist_Dashboard.pbit` |

Every table, definition and data-quality decision is documented in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).

---

## SQL analysis highlights

The seven questions in `02_analysis.ipynb` each practice a different technique:

| Question | Technique |
|---|---|
| Monthly revenue and orders | Join fan-out (`COUNT(DISTINCT)`), half-open date ranges |
| Top 10 categories (English names) | 4-table join, `LEFT JOIN` + `COALESCE` fallback |
| Real repeat customer rate | CTE on `customer_unique_id`, conditional aggregation |
| Late delivery rate by state | Date-only comparison, `HAVING` to exclude small groups |
| Late delivery vs. review score | Two CTEs, `ROW_NUMBER() OVER (PARTITION BY …)` for one review per order, conditional `AVG` |
| Payment types and installments | Aggregating to order level before analysis |
| Revenue and customers by region | `CASE` mapping of 27 states to 5 regions, window-function percentages |

**Traps handled along the way:** `customer_id` is created per order (real customers use `customer_unique_id`); items and payments fan out over orders; timestamps cut off the last day of a `BETWEEN` range; estimated delivery dates are stored at midnight, so lateness is compared by date, not time.

---

## AI review tagging (Claude API)

40,668 customer review comments, written in Portuguese, were tagged by **Claude Haiku 5.5** through the **Batch API**:
- **Sentiment:** positive, neutral or negative
- **1 to 3 topic tags** from a fixed list of 12 (for example `delivery_delay`, `not_received`, `damaged_defective`, `product_quality`)

A fixed tag list makes the output countable in SQL and Power BI. The list was refined by testing on real reviews: `delivery_on_time` and `general_satisfaction` were added after test samples showed gaps.

**Cost:** $1.46 actual, against a $1.29 estimate from a 20-review pilot. 0 failed requests, 0 invalid tags.

### Validation: measuring the AI against known facts
| Check | Result |
|---|---|
| Sentiment vs. star rating | About **93%** of 1-star reviews read as negative, and about **93%** of 5-star reviews as positive |
| `delivery_delay` vs. actual late orders | **56.2%** of delay-tagged reviews were on late orders, **8×** the 6.8% baseline. Most of the rest were slow deliveries that still arrived within Olist's generous estimated window. |
| `not_received` vs. order status | **27.4%** of these orders were never delivered, about **9×** the baseline |
| ID copying | 3 of 40,668 review IDs were mis-copied by the model (0.01%). A future version would number reviews within each request instead of asking the model to copy long IDs. |

**A selection-bias note:** 76.5% of 1-star reviews include a comment, compared with 31.2% of 4-star reviews, so tag and sentiment shares describe customers who commented, not all customers.

---

## Data model (star schema)

```mermaid
erDiagram
    dim_customer ||--o{ fact_order_items : customer_id
    dim_customer ||--o{ fact_orders : customer_id
    dim_product ||--o{ fact_order_items : product_id
    dim_seller ||--o{ fact_order_items : seller_id
    dim_date ||--o{ fact_order_items : purchase_date
    dim_date ||--o{ fact_orders : purchase_date
    fact_orders }o--o{ bridge_review_tags : review_id
```

| Table | Grain | Rows |
|---|---|---|
| `dim_customer` | order's customer | 99,441 |
| `dim_product` | product | 32,951 |
| `dim_seller` | seller | 3,095 |
| `dim_date` | day (built in Power BI with DAX) | 608 |
| `fact_order_items` | item sold (delivered orders, Jan 2017–Aug 2018) | 109,880 |
| `fact_orders` | order (delivered, same window), with late flag, delivery days, latest review and AI sentiment | 96,211 |
| `bridge_review_tags` | review-and-tag pair (many-to-many) | 59,572 |

**Design decisions:**
- **Two fact tables at their natural grain:** revenue at the item level, delivery and reviews at the order level, so neither double-counts.
- **`dim_customer` keyed on `customer_id`:** each order keeps the region it shipped to (23 customers ordered from two regions).
- **`is_late` stored as 1/0:** in DAX, `AVERAGE(fact_orders[is_late])` is the late rate.
- **Reconciled:** the fact tables reproduce the SQL analysis totals exactly (R$13,181,027 revenue, 96,211 orders).

![Model view](Images/model_view.png)

---

## Power BI

**DAX measures:** Revenue, Orders, Customers, Avg Order Value, Late Rate, Avg Review Score, Avg Delivery Days, Negative Review %, Tagged Reviews, Reviewed Orders. Each one was checked against the SQL results.

**Row-level security:** five regional manager roles (for example Northeast Mgr) filter `dim_customer[region]`. The filter flows through the star schema to both fact tables and the review-tag bridge, so one rule secures every visual. Tested with **View as**:

![RLS view as Northeast manager](Images/rls_northeast.png)

**Note on static text:** text boxes are not filtered by RLS. The Key Findings box here contains only non-sensitive national figures; in a production report, anything confidential should come from measures, not typed text.

**A bug caught during the build:** Negative Review % first showed 12% instead of about 29%. Empty sentiment cells had loaded as empty text, which `ISBLANK` doesn't catch, so the denominator counted every order. Filtering on the three real sentiment values fixed it.

---

## How to run it

1. Download the dataset from Kaggle (link below) and unzip the 9 CSVs into `data/raw/`.
2. Install packages: `python -m pip install pandas anthropic python-dotenv`
3. Load the database: `python load_data.py`
4. *(Optional, for AI tagging)* Create a `.env` file with `ANTHROPIC_API_KEY=your-key-here`, then run `python tag_submit.py`, wait for the batch to finish, and run `python tag_collect.py`.
5. Build the model: `python build_model.py` (writes the CSVs to `data/model/`)
6. Open `powerbi/Olist_Dashboard.pbit` in Power BI Desktop. If it asks for the data location, point it to your `data/model/` folder (**Transform data → Data source settings**).

## Tools
Python (pandas, sqlite3), SQL (SQLite), Claude API (Batch API, Claude Haiku 5.5), Power BI (Power Query, DAX, row-level security), Git/GitHub

## Data and license
Olist. *Brazilian E-Commerce Public Dataset by Olist*. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The data was cleaned and modeled for this non-commercial portfolio analysis. Raw data, the database and the data-filled `.pbix` file are not included in this repository; the `.pbit` template contains the report and model without data.
