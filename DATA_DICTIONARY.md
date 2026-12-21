# Data Dictionary: Olist E-Commerce Analysis

Every table in `data/olist.db`: what it holds, its grain (what one row represents), its key, and how it joins to other tables.

Row counts are from the load script and the build scripts. Tables marked *(planned)* are not built yet, so their columns and counts will be filled in once they exist.

---

## Key definitions

These rules apply to every analysis and model table unless a section says otherwise.

| Term | Definition |
|---|---|
| **Revenue** | `SUM(order_items.price)`: product sales only. Freight (`freight_value`) is reported separately. Payments include freight, so payment totals are higher than revenue. |
| **Completed sale** | `order_status = 'delivered'` (97.0% of orders) |
| **Analysis window** | Orders purchased `>= '2017-01-01'` and `< '2018-09-01'` (Jan 2017 to Aug 2018). Months outside it have very few orders. |
| **Late delivery** | `date(order_delivered_customer_date) > date(order_estimated_delivery_date)`. Dates are compared without times, so arriving on the estimated day counts as on time. |
| **Real customer** | `customer_unique_id`. `customer_id` is created fresh for every order. |
| **Region** | Brazil's 5 official regions, mapped from state codes (see the table at the end). |
| **Currency** | Brazilian reais (R$) |

---

## 1. Raw tables

Loaded by `load_data.py` from the original Kaggle CSVs. The short table names come from the `TABLES` dictionary in that script.

| Table | Source CSV | Grain (one row per…) | Key | Joins to | Rows |
|---|---|---|---|---|---|
| `customers` | olist_customers_dataset.csv | customer per order | `customer_id` | orders | 99,441 |
| `orders` | olist_orders_dataset.csv | order | `order_id` | customers, order_items, payments, reviews | 99,441 |
| `order_items` | olist_order_items_dataset.csv | item in an order | `order_id` + `order_item_id` | orders, products, sellers | 112,650 |
| `payments` | olist_order_payments_dataset.csv | payment in an order | `order_id` + `payment_sequential` | orders | 103,886 |
| `reviews` | olist_order_reviews_dataset.csv | review per order | `review_id` (not unique, see notes) | orders | 99,224 |
| `products` | olist_products_dataset.csv | product | `product_id` | order_items, category_translation | 32,951 |
| `sellers` | olist_sellers_dataset.csv | seller | `seller_id` | order_items | 3,095 |
| `category_translation` | product_category_name_translation.csv | category | `product_category_name` | products | 71 |
| `geolocation` | olist_geolocation_dataset.csv | location point (many per zip prefix) | none | customers, sellers (zip prefix) | 1,000,163 |

### Join paths

| From | To | On |
|---|---|---|
| orders | customers | `customer_id` |
| orders | order_items | `order_id` |
| orders | payments | `order_id` |
| orders | reviews | `order_id` |
| order_items | products | `product_id` |
| order_items | sellers | `seller_id` |
| products | category_translation | `product_category_name` |
| customers / sellers | geolocation | zip code prefix (aggregate geolocation first) |

### Data quality notes

| Table | Finding | How it's handled |
|---|---|---|
| customers | `customer_id` is one per order; 96,096 distinct `customer_unique_id` | Count people with `customer_unique_id` |
| customers | 23 customers appear in two regions (likely moved) | `dim_customer` is keyed on `customer_id`, so each order keeps its shipping state |
| orders | 8 delivered orders have no delivery date | Excluded from late-delivery calculations |
| orders | Very few orders before Jan 2017 or after Aug 2018; Nov 2016 has none | Trend analysis uses the analysis window |
| orders | Dates are stored as text | Use `date()`, `strftime()` or `julianday()`; filter timestamps with half-open ranges |
| order_items / payments | Several rows per order | Aggregate to order level before joining to avoid fan-out |
| payments | 2 payments recorded with 0 installments (both `payment_sequential = 2`, payment #1 missing) | Noted; too few to affect results |
| reviews | 547 orders have more than one review | Keep the latest review per order (`ROW_NUMBER`) |
| reviews | 309 duplicate `review_id` rows (one review linked to several orders) | Use `DISTINCT review_id` when one row per review is needed |
| reviews | 41.3% of reviews have a comment; low scores are far more likely to include one (76.5% of 1-star vs. 31.2% of 4-star) | Tag frequencies describe commenters, not all customers |
| products | 610 products have no category | Labeled `uncategorized` in `dim_product` |
| products | `product_name_lenght` and `product_description_lenght` are misspelled in the source | Left as-is in raw; correct in any model table that uses them |
| category_translation | 2 categories have no English name (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`) | Manual translations in `dim_product` |
| geolocation | Many rows per zip prefix | Not joined directly; average lat/lng per prefix if needed |

---

## 2. AI tables

Built by `tag_submit.py` and `tag_collect.py` using the Claude API (Batch API, model `claude-haiku-5-5`). The prompt and tag list are in `tag_prompt.py`.

| Table | Grain (one row per…) | Columns | Joins to | Rows |
|---|---|---|---|---|
| `review_sentiment` | tagged review | `review_id`, `sentiment` (positive / neutral / negative) | reviews (`review_id`) | 40,668 |
| `review_tags` | review-and-tag pair (1 to 3 tags per review) | `review_id`, `tag` | review_sentiment, reviews (`review_id`) | 59,572 |

**Tag list (12):** `delivery_delay`, `delivery_on_time`, `not_received`, `damaged_defective`, `wrong_or_missing_item`, `not_as_described`, `product_quality`, `packaging`, `customer_service`, `would_recommend`, `general_satisfaction`, `other`

**Notes:**
- Only reviews with a comment were tagged (40,668 distinct reviews).
- 3 `review_id` values were mis-copied by the model and don't match the reviews table (0.01%).
- Cost: $1.46 actual, vs. $1.29 estimated from a 20-review pilot.

---

## 3. Model tables (star schema for Power BI)

Built by `build_model.py` and exported to `data/model/` as CSVs for Power BI.

| Table | Type | Grain (one row per…) | Key | Rows |
|---|---|---|---|---|
| `dim_customer` | Dimension | order's customer | `customer_id` | 99,441 |
| `dim_product` | Dimension | product | `product_id` | 32,951 |
| `dim_seller` | Dimension | seller | `seller_id` |3,095 |
| `fact_order_items` | Fact | item sold (delivered orders, analysis window) | `order_id` + `order_item_id` |109,880 |
| `fact_orders` | Fact | order (delivered orders, analysis window) | `order_id` |96,211 |
| `bridge_review_tags` | Bridge (from the AI step) | review-and-tag pair | `review_id` + `tag` | 59,572 |
| Date table | Dimension (created in Power BI with DAX) | day | date | |

### Columns

**dim_customer**: `customer_id`, `customer_unique_id`, `customer_state`, `region`

**dim_product**: `product_id`, `category` (English name, manual translation, or `uncategorized`)

**dim_seller** : `seller_id`, `seller_state`, `seller_region`

**fact_order_items** : `order_id`, `order_item_id`, `product_id`, `seller_id`, `customer_id`, `purchase_date`, `price`, `freight_value`

**fact_orders** :  `order_id`, `customer_id`, `purchase_date`, `is_late` (1 = late, 0 = on time, blank = no delivery date), `delivery_days`, `review_id`, `review_score`, `sentiment`

**bridge_review_tags**: `review_id`, `tag`

### Relationships in Power BI

| From | To | On | Type |
|---|---|---|---|
| dim_customer | fact_order_items, fact_orders | `customer_id` | One to many |
| dim_product | fact_order_items | `product_id` | One to many |
| dim_seller | fact_order_items | `seller_id` | One to many |
| dim_date | fact_order_items, fact_orders | `Date` → `purchase_date` | One to many |
| fact_orders | bridge_review_tags | `review_id` | Many to many (fact_orders filters bridge; 473 orders share a review) |

Row-level security filters `dim_customer[region]`, and the filter flows to both fact tables.

---

## Region mapping

| Region | States |
|---|---|
| North | AC, AP, AM, PA, RO, RR, TO |
| Northeast | AL, BA, CE, MA, PB, PE, PI, RN, SE |
| Central-West | DF, GO, MT, MS |
| Southeast | ES, MG, RJ, SP |
| South | PR, RS, SC |

---

## Source and license

Olist. *Brazilian E-Commerce Public Dataset by Olist*. Kaggle. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce. Licensed under CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). The data was cleaned and modeled for analysis; raw data is not included in this repository.
