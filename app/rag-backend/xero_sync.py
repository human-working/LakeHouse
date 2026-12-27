"""Fetch Xero Data data and upload it to a Databricks volume.

Needs these environment variables XERO_CLIENT_ID, XERO_CLIENT_SECRET, DATABRICKS_HOST
          DATABRICKS_TOKEN
"""

from pathlib import Path

from databricks.sdk import WorkspaceClient

from xero import snapshot


VOLUME = "/Volumes/demo/xero_raw/files"


result = snapshot()      # step 1: fetch from HubSpot and save as JSON
w = WorkspaceClient()    # step 2: connect to Databricks

for name in ["contacts", "invoices", ]:    
    with open(Path(result["saved_to"]) / f"{name}.json", "rb") as f:
        w.files.upload(f"{VOLUME}/{name}.json", f, overwrite=True)

print("uploaded", result["counts"])
