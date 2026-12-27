# Databricks notebook source
# Loads the uploaded Xero invoices into a bronze table.
# It's called invoices_json because the Xero connector owns the table called invoices.

import json
from datetime import datetime, timezone

now = datetime.now(timezone.utc)
with open("/Volumes/demo/xero_raw/files/invoices.json", encoding="utf-8") as f:
    records = json.load(f)["Invoices"]
rows = [(x["InvoiceID"], json.dumps(x), now) for x in records]
(spark.createDataFrame(rows, "id string, raw_json string, snapshot_at timestamp")
    .write.mode("append").saveAsTable("demo.xero_raw.invoices_json"))
print("invoices", len(rows))
