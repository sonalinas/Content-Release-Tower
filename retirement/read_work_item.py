"""Stage 1: read an Azure DevOps work item and show retirement-related fields.

READ-ONLY. This script only sends GET requests. It never changes Azure DevOps.

Usage:
    python -m retirement.read_work_item <work_item_id>
    python -m retirement.read_work_item <work_item_id> --all-fields
    python -m retirement.read_work_item <work_item_id> --json

Settings come from environment variables (or a local .env file):
    ADO_ORG      Azure DevOps organization name
    ADO_PROJECT  Azure DevOps project name
    ADO_PAT      Personal access token with Work Items (Read) scope only
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_VERSION = "7.1"

# Standard fields we always show. Custom field names (retirement date,
# publishing flag, etc.) are not known yet; run with --all-fields to find
# them, then add them to config/retirement_fields.json.
STANDARD_FIELDS = {
    "System.Id": "ID",
    "System.WorkItemType": "Type",
    "System.Title": "Title",
    "System.State": "State",
    "System.Tags": "Tags",
    "System.AreaPath": "Area path",
    "System.IterationPath": "Iteration",
    "System.AssignedTo": "Assigned to",
    "System.ChangedDate": "Last changed",
}

LIVE_TAG = os.environ.get("ADO_LIVE_TAG", "ILT live")
FIELD_MAP_FILE = Path(__file__).resolve().parent.parent / "config" / "retirement_fields.json"


def load_env_file(path: Path = Path(".env")) -> None:
    """Load KEY=VALUE lines from a local .env file without overriding real env vars."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_settings() -> tuple[str, str, str]:
    missing = [k for k in ("ADO_ORG", "ADO_PROJECT", "ADO_PAT") if not os.environ.get(k)]
    if missing:
        sys.exit(f"Missing settings: {', '.join(missing)}. See README.md > Configuration.")
    return os.environ["ADO_ORG"], os.environ["ADO_PROJECT"], os.environ["ADO_PAT"]


def ado_get(url: str, pat: str) -> dict:
    """Send a read-only GET request to Azure DevOps."""
    token = base64.b64encode(f":{pat}".encode()).decode()
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"Authorization": f"Basic {token}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        hints = {
            401: "The token was rejected. Check ADO_PAT and that it has not expired.",
            403: "Access denied. Check the token has Work Items (Read) scope.",
            404: "Work item not found. Check the ID, organization and project.",
        }
        sys.exit(f"Azure DevOps returned {err.code}. {hints.get(err.code, '')}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach Azure DevOps: {err.reason}")


def load_custom_fields() -> dict:
    if FIELD_MAP_FILE.exists():
        return json.loads(FIELD_MAP_FILE.read_text(encoding="utf-8")).get("fields", {})
    return {}


def fetch_work_item(org: str, project: str, pat: str, work_item_id: int) -> dict:
    url = (
        f"https://dev.azure.com/{org}/{project}/_apis/wit/workitems/{work_item_id}"
        f"?$expand=relations&api-version={API_VERSION}"
    )
    return ado_get(url, pat)


def format_value(value) -> str:
    if isinstance(value, dict):
        return value.get("displayName") or value.get("uniqueName") or json.dumps(value)
    return "" if value is None else str(value)


def summarize(item: dict) -> dict:
    fields = item.get("fields", {})
    summary = {label: format_value(fields.get(ref)) for ref, label in STANDARD_FIELDS.items()}
    summary["ID"] = str(item.get("id", ""))

    for label, ref in load_custom_fields().items():
        if ref:
            summary[label] = format_value(fields.get(ref))

    tags = [t.strip() for t in (fields.get("System.Tags") or "").split(";") if t.strip()]
    summary[f"Has '{LIVE_TAG}' tag"] = "Yes" if any(t.lower() == LIVE_TAG.lower() for t in tags) else "No"

    links = []
    for rel in item.get("relations") or []:
        url = rel.get("url", "")
        if "/workItems/" in url:
            links.append({
                "relation": rel.get("attributes", {}).get("name") or rel.get("rel"),
                "id": url.rsplit("/", 1)[-1],
            })
    summary["Linked work items"] = links
    return summary


def print_summary(summary: dict) -> None:
    links = summary.pop("Linked work items", [])
    width = max(len(k) for k in summary)
    print("\nRetirement view (read-only)\n" + "-" * 40)
    for key, value in summary.items():
        print(f"{key.ljust(width)} : {value}")
    print(f"\nLinked work items ({len(links)}):")
    for link in links:
        print(f"  - {link['relation']}: {link['id']}")
    if not links:
        print("  (none)")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Read an Azure DevOps work item (read-only).")
    parser.add_argument("work_item_id", type=int)
    parser.add_argument("--all-fields", action="store_true", help="List every field name and value")
    parser.add_argument("--json", action="store_true", help="Print the summary as JSON")
    args = parser.parse_args(argv)

    load_env_file()
    org, project, pat = get_settings()
    item = fetch_work_item(org, project, pat, args.work_item_id)

    if args.all_fields:
        for ref, value in sorted(item.get("fields", {}).items()):
            print(f"{ref} = {format_value(value)}")
        return

    summary = summarize(item)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print_summary(summary)


if __name__ == "__main__":
    main()
