MODEL = "claude-haiku-5-5"

TAGS = [
    "delivery_delay", "delivery_on_time", "not_received", "damaged_defective",
    "wrong_or_missing_item", "not_as_described", "product_quality", "packaging",
    "customer_service", "would_recommend","general_satisfaction", "other",
]

SYSTEM_PROMPT = f"""You tag Brazilian e-commerce customer reviews written in Portuguese.

For each review, return:
- sentiment: exactly one of positive, neutral, negative
- tags: 1 to 3 tags, chosen only from this list: {", ".join(TAGS)}

Rules:
- Only tag topics the customer clearly states. Do not guess from hints.
- Use delivery_delay for late or slow delivery. Use not_received only if the customer says the item never arrived.
- Use other only when no tag fits.
- Use damaged_defective for broken or malfunctioning items. Use product_quality for opinions about how good or bad the item is. 
- Base sentiment on customer's overall tone, not a single complaint.

Return only a JSON array, with no other text, in this form:
[{{"review_id": "...", "sentiment": "...", "tags": ["...", "..."]}}]"""