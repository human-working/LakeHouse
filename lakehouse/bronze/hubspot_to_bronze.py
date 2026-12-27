# Databricks notebook source
# Loads the uploaded HubSpot JSON files into bronze tables.
# Each run adds a full snapshot, stamped with the load time.

import json
from datetime import datetime, timezone

now = datetime.now(timezone.utc)
for obj in ["companies", "contacts", "deals"]:
    with open(f"/Volumes/demo/hubspot_raw/files/{obj}.json", encoding="utf-8") as f:
        records = json.load(f)[obj]
    rows = [(x["id"], json.dumps(x), now) for x in records]
    (spark.createDataFrame(rows, "id string, raw_json string, snapshot_at timestamp")
        .write.mode("append").saveAsTable(f"demo.hubspot_raw.{obj}"))
    print(obj, len(rows))
