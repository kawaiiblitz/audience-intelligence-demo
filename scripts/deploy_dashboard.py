"""
Crea el Lakeview dashboard en el workspace.
Uso: python3 scripts/deploy_dashboard.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

DASH = Path(__file__).parent.parent / "dashboard" / "audience_intelligence.lvdash.json"
PROFILE = os.environ.get("DATABRICKS_PROFILE", "fe-vm-serverless-stable-rtpa")
WAREHOUSE = os.environ.get("WAREHOUSE_ID", "960301858d2768fd")
PARENT_PATH = os.environ.get(
    "PARENT_PATH", "/Workspace/Users/raquel.pena@databricks.com"
)
DISPLAY_NAME = "Audience Intelligence · Banca MX"


def call(method, path, payload=None):
    cmd = ["databricks", "--profile", PROFILE, "api", method, path]
    if payload is not None:
        cmd.extend(["--json", json.dumps(payload)])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"FAIL {method} {path}: {r.stderr}")
        sys.exit(1)
    return json.loads(r.stdout) if r.stdout.strip() else {}


def main():
    serialized = DASH.read_text()
    # Validate JSON
    json.loads(serialized)

    # Check si ya existe (por nombre)
    print(f"Buscando dashboards existentes con nombre '{DISPLAY_NAME}'...")
    existing = call("get", "/api/2.0/lakeview/dashboards?page_size=200")
    found = None
    for d in existing.get("dashboards", []):
        if d.get("display_name") == DISPLAY_NAME:
            found = d
            break

    payload = {
        "display_name": DISPLAY_NAME,
        "warehouse_id": WAREHOUSE,
        "serialized_dashboard": serialized,
        "parent_path": PARENT_PATH,
    }
    if found:
        dash_id = found["dashboard_id"]
        print(f"Update dashboard existente: {dash_id}")
        # Update con etag
        etag = found.get("etag")
        if etag:
            payload["etag"] = etag
        out = call("patch", f"/api/2.0/lakeview/dashboards/{dash_id}", payload)
    else:
        print("Creando dashboard nuevo...")
        out = call("post", "/api/2.0/lakeview/dashboards", payload)

    dash_id = out.get("dashboard_id") or (found and found["dashboard_id"])
    print(f"\nOK dashboard_id: {dash_id}")
    print(f"URL: https://fevm-serverless-stable-rtpa.cloud.databricks.com/dashboardsv3/{dash_id}/published")

    # Publish
    print("\nPublicando...")
    call("post", f"/api/2.0/lakeview/dashboards/{dash_id}/published", {
        "warehouse_id": WAREHOUSE,
    })
    print("Publicado.")


if __name__ == "__main__":
    main()
