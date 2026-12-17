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