import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).parent
RAW = BASE / "data" / "raw"
DB_PATH = BASE / "data" / "olist.db"

TABLES = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

conn = sqlite3.connect(DB_PATH)
for table, file_name in TABLES.items():
    df = pd.read_csv(RAW / file_name)
    df.to_sql(table, conn, if_exists="replace", index=False)
    print(f"{table:<22} {len(df):>9,} rows")
conn.close()
print(f"\nDatabase saved to {DB_PATH}")
