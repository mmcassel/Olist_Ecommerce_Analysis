import json
import sqlite3
from pathlib import Path

import anthropic
import pandas as pd
from dotenv import load_dotenv

from tag_prompt import TAGS

BASE = Path(__file__).parent
DB_PATH = BASE / "data" / "olist.db"
BATCH_ID_FILE = BASE / "data" / "batch_id.txt"

load_dotenv(BASE / ".env")
client = anthropic.Anthropic()

batch_id = BATCH_ID_FILE.read_text().strip()
batch = client.messages.batches.retrieve(batch_id)

if batch.processing_status != "ended":
    print(f"Batch still processing: {batch.request_counts}")
    raise SystemExit

sentiment_rows = []
tag_rows = []
failed_chunks = []
invalid_tags = []

for entry in client.messages.batches.results(batch_id):
    if entry.result.type != "succeeded":
        failed_chunks.append(entry.custom_id)
        continue

    message = entry.result.message
    if message.stop_reason == "max_tokens":
        failed_chunks.append(entry.custom_id)
        continue

    text = ""
    for block in message.content:
        if block.type == "text":
            text += block.text
    clean = text.strip().removeprefix("```json").removesuffix("```").strip()

    try:
        items = json.loads(clean)
    except json.JSONDecodeError:
        failed_chunks.append(entry.custom_id)
        continue

    for item in items:
        sentiment_rows.append({"review_id": item["review_id"], "sentiment": item["sentiment"]})
        for tag in item["tags"]:
            if tag in TAGS:
                tag_rows.append({"review_id": item["review_id"], "tag": tag})
            else:
                invalid_tags.append(tag)

conn = sqlite3.connect(DB_PATH)
pd.DataFrame(sentiment_rows).to_sql("review_sentiment", conn, if_exists="replace", index=False)
pd.DataFrame(tag_rows).to_sql("review_tags", conn, if_exists="replace", index=False)
conn.close()

print(f"Reviews tagged:  {len(sentiment_rows):,}")
print(f"Tag rows:        {len(tag_rows):,}")
print(f"Failed chunks:   {len(failed_chunks)}")
print(f"Invalid tags:    {len(invalid_tags)} {sorted(set(invalid_tags))}")