"""Fetch HubSpot data and upload it to a Databricks volume.

Needs three environment variables: HUBSPOT_TOKEN, DATABRICKS_HOST, DATABRICKS_TOKEN.
"""

from pathlib import Path

from databricks.sdk import WorkspaceClient

from hubspot import snapshot

VOLUME = "/Volumes/demo/hubspot_raw/files"

result = snapshot()      # step 1: fetch from HubSpot and save as JSON
w = WorkspaceClient()    # step 2: connect to Databricks

for name in ["companies", "contacts", "deals"]:    
    with open(Path(result["saved_to"]) / f"{name}.json", "rb") as f:
        w.files.upload(f"{VOLUME}/{name}.json", f, overwrite=True)

print("uploaded", result["counts"])
