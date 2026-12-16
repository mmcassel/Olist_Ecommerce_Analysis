import sqlite3
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

from tag_prompt import MODEL, SYSTEM_PROMPT

BASE = Path(__file__).parent
DB_PATH = BASE / "data" / "olist.db"
BATCH_ID_FILE = BASE / "data" / "batch_id.txt"
CHUNK_SIZE = 20

load_dotenv(BASE / ".env")
client = anthropic.Anthropic()

conn = sqlite3.connect(DB_PATH)
reviews = pd.read_sql("""
SELECT DISTINCT review_id, review_comment_message
FROM reviews
WHERE review_comment_message IS NOT NULL
""", conn)
conn.close()

requests = []
for start in range(0, len(reviews), CHUNK_SIZE):
    chunk = reviews.iloc[start:start + CHUNK_SIZE]
    lines = []
    for _, row in chunk.iterrows():
        lines.append(f"review_id: {row['review_id']}\nreview: {row['review_comment_message']}")
    requests.append({
        "custom_id": f"chunk_{start}",
        "params": {
            "model": MODEL,
            "max_tokens": 4000,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": "\n\n".join(lines)}],
        },
    })

batch = client.messages.batches.create(requests=requests)
BATCH_ID_FILE.write_text(batch.id)
print(f"Submitted {len(requests):,} requests ({len(reviews):,} reviews). Batch ID: {batch.id}")