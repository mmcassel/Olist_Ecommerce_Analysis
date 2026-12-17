import sqlite3
from pathlib import Path

import pandas as pd
BASE = Path(__file__).parent
DB_PATH = BASE / "data" / "olist.db"
MODEL_DIR = BASE / "data" / "model"

MODEL_SQL = {
    "dim_customer": """
        SELECT
        c.customer_id, 
        c.customer_unique_id, 
        c.customer_state, 
        CASE
            WHEN c.customer_state IN ('AC','AP','AM','PA','RO','RR','TO') THEN 'North'
            WHEN c.customer_state IN ('AL','BA','CE','MA','PB','PE','PI','RN','SE') THEN 'Northeast'
            WHEN c.customer_state IN ('DF','GO','MT','MS') THEN 'Central-West'
            WHEN c.customer_state IN ('ES','MG','RJ','SP') THEN 'Southeast'
            WHEN c.customer_state IN ('PR','RS','SC') THEN 'South'
            ELSE 'Unknown'
        END AS region
    FROM customers AS c
    """,
    "dim_product": """
        SELECT
        p.product_id,
        COALESCE(
            t.product_category_name_english,
            CASE p.product_category_name
                WHEN 'pc_gamer' THEN 'pc_gaming'
                WHEN 'portateis_cozinha_e_preparadores_de_alimentos' THEN 'portable_kitchen_appliances'
            END,
            'uncategorized'
        ) AS category
    FROM products AS p
    LEFT JOIN category_translation AS t
        ON p.product_category_name = t.product_category_name
""",
"dim_seller": """
    SELECT
        s.seller_id,
        s.seller_state,
        CASE
            WHEN s.seller_state IN ('AC','AP','AM','PA','RO','RR','TO') THEN 'North'
            WHEN s.seller_state IN ('AL','BA','CE','MA','PB','PE','PI','RN','SE') THEN 'Northeast'
            WHEN s.seller_state IN ('DF','GO','MT','MS') THEN 'Central-West'
            WHEN s.seller_state IN ('ES','MG','RJ','SP') THEN 'Southeast'
            WHEN s.seller_state IN ('PR','RS','SC') THEN 'South'
            ELSE 'Unknown'
        END AS seller_region 

    FROM sellers AS s
""",
"fact_order_items": """
    SELECT
        oi.order_id, 
        oi.order_item_id, 
        oi.product_id, 
        oi.seller_id, 
        o.customer_id, 
        date(o.order_purchase_timestamp) AS purchase_date, 
        oi.price,
        oi.freight_value
    FROM order_items AS oi
    JOIN orders AS o
    ON oi.order_id = o.order_id
    WHERE o.order_status = 'delivered'
                AND o.order_purchase_timestamp >= '2017-01-01'
                AND o.order_purchase_timestamp < '2018-09-01'
""",
"fact_orders": """
    WITH latest_review AS (
            SELECT
                order_id,
                review_id,
                review_score,
                ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_creation_date DESC) AS rn
            FROM reviews
        )
        SELECT
            o.order_id,
            o.customer_id,
            date(o.order_purchase_timestamp) AS purchase_date,
            CASE
                WHEN o.order_delivered_customer_date IS NULL THEN NULL
                WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date) THEN 1
                ELSE 0
            END AS is_late,
            ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp), 1) AS delivery_days,
            r.review_id,
            r.review_score,
            s.sentiment
        FROM orders AS o
        LEFT JOIN latest_review AS r
            ON o.order_id = r.order_id AND r.rn = 1
        LEFT JOIN review_sentiment AS s
            ON r.review_id = s.review_id
        WHERE o.order_status = 'delivered'
            AND o.order_purchase_timestamp >= '2017-01-01'
            AND o.order_purchase_timestamp < '2018-09-01'
    """,
"bridge_review_tags":"""
    SELECT review_id, tag
        FROM review_tags
""",
}
conn = sqlite3.connect(DB_PATH)
MODEL_DIR.mkdir(exist_ok=True)

for table, sql in MODEL_SQL.items():
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(f"CREATE TABLE {table} AS {sql}")
    df = pd.read_sql(f"SELECT * FROM {table}", conn)
    df.to_csv(MODEL_DIR / f"{table}.csv", index=False)
    print(f"{table:<20} {len(df):>9,} rows")

conn.commit()
conn.close()