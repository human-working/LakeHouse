# Databricks notebook source
# MAGIC %pip install pymupdf

# COMMAND ----------

# Reads the contract PDFs with PyMuPDF and saves one row per contract.

import re
import pymupdf
from datetime import datetime
from pathlib import Path

FOLDER = "/Volumes/demo/bronze/contracts"

def read_pdf(path):
    with pymupdf.open(path) as doc:
        return " ".join(" ".join(page.get_text() for page in doc).split())

def find(pattern, text):
    match = re.search(pattern, text)
    return match.group(1) if match else None

def to_date(s):
    for fmt in ("%d %B %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s or "", fmt).date()
        except ValueError:
            pass

rows = []
for pdf in sorted(Path(FOLDER).glob("NDS-2026-1*.pdf")):
    text = read_pdf(pdf)
    value = find(r"total value of this agreement is [A-Z]{3} ([\d,.]+\d)", text)
    notice = find(r"by giving (\d+) days' written notice", text)
    rows.append((
        pdf.name,
        find(r"Contract reference: (NDS-\d{4}-\d{3})", text),
        find(r"Page 1 (.+?) Contract reference:", text),
        find(r"and ([^()]+?), website", text),
        to_date(find(r"takes effect on (.+?) and continues", text)),
        to_date(find(r"continues until (.+?), unless", text)),
        find(r"total value of this agreement is ([A-Z]{3}) ", text),
        float(value.replace(",", "")) if value else None,
        int(notice) if notice else None,
        "Not yet signed" not in text,
        find(r"varies .+? (NDS-\d{4}-\d{3})", text),
    ))

columns = """file_name string, contract_id string, contract_type string, customer string,
             start_date date, end_date date, currency string, total_value double,
             notice_days int, is_signed boolean, amends_contract_id string"""

(spark.createDataFrame(rows, columns)
    .write.mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable("demo.silver.contracts"))

display(spark.table("demo.silver.contracts"))
