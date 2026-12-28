
import re
import pymupdf
from pathlib import Path

FOLDER = "/Volumes/demo/bronze/contracts"
pdf = sorted(Path(FOLDER).glob("NDS-2026-1*.pdf"))[0]
rows = []

with pymupdf.open(pdf) as doc:
    text = "\n".join(page.get_text() for page in doc)

    parts = re.split(r"(?m)^(\d+\. .+)", text)
    titles = parts[1::2]
    bodies = parts[2::2]

for title, body in zip(titles, bodies):
    rows.append((pdf.name[:12], title,  bodies))

(spark.createDataFrame(rows, "id string, clause_title string, clause_body string").write.mode("append").saveAsTable("demo.silver.table_name"))