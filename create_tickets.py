#!/usr/bin/env python3
"""
Reads the CSV and outputs a JSON array of ticket payloads to create.
Skips row #35 (already created) and the summary row #108-177.
Also skips row #36 (already created as 39eefc8f).
"""
import csv
import json

rows_to_skip = {"35", "36", "108–177", "108\u2013177"}

tickets = []
with open("3-15_batch.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        row_num = row.get("#", "").strip()
        # Skip already-created and summary rows
        if row_num in rows_to_skip or "–" in row_num or "-" in row_num and len(row_num) > 3:
            continue
        
        cti_cat = row.get("CTI Category", "").strip()
        cti_type = row.get("CTI Type", "").strip()
        cti_item = row.get("CTI Item", "").strip()
        dso_ids = row.get("DSO ID(s)", "").strip()
        
        if not cti_cat or not cti_type or not cti_item:
            continue
            
        tickets.append({
            "row": row_num,
            "category": cti_cat,
            "type": cti_type,
            "item": cti_item,
            "dsos": dso_ids
        })

print(json.dumps(tickets, indent=2))
print(f"\nTotal tickets to create: {len(tickets)}")
