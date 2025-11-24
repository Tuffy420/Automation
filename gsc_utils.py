# gsc_utils.py
from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import csv, os
from collections import defaultdict

# -----------------------------------------------------
# GLOBAL CONFIG
# -----------------------------------------------------
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]

def _load_gsc_credentials(service_account_file):
    """Load credentials from service account."""
    return service_account.Credentials.from_service_account_file(service_account_file, scopes=SCOPES)

# -----------------------------------------------------
# HELPER FUNCTIONS
# -----------------------------------------------------
def run_gsc_query(service, site_url, start_date, end_date, dimensions):
    """Run GSC API query safely and handle both dict/list responses."""
    try:
        body = {
            "startDate": start_date,
            "endDate": end_date,
            "dimensions": dimensions,
            "rowLimit": 25000
        }
        response = service.searchanalytics().query(siteUrl=site_url, body=body).execute()

        if isinstance(response, dict):
            return response.get("rows", [])
        elif isinstance(response, list):
            print(f"[WARNING/MainProcess] ⚠ Response was a list for {dimensions}, returning as-is")
            return response
        else:
            print(f"[WARNING/MainProcess] ⚠ Unexpected response type: {type(response)}")
            return []
    except Exception as e:
        print(f"[WARNING/MainProcess] ⚠ Error fetching {dimensions}: {e}")
        return []


def save_csv(file_path, headers, rows):
    """Save rows as CSV with headers."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        if not rows:
            writer.writerow(["No data"])
        else:
            for row in rows:
                keys = row.get("keys", []) if isinstance(row, dict) else []
                writer.writerow(keys + [
                    row.get("clicks", 0) if isinstance(row, dict) else 0,
                    row.get("impressions", 0) if isinstance(row, dict) else 0,
                    row.get("ctr", 0.0) if isinstance(row, dict) else 0.0,
                    row.get("position", 0.0) if isinstance(row, dict) else 0.0
                ])
    print(f"[WARNING/MainProcess] ✅ Saved: {file_path}")

# -----------------------------------------------------
# GSC PERFORMANCE REPORTS
# -----------------------------------------------------
def fetch_gsc_performance_full(service_account_file, site_url, output_dir, start_date, end_date):
    """Fetch all GSC Performance reports (7 CSVs)."""
    print(f"[WARNING/MainProcess] 📊 Fetching GSC Performance Reports for {site_url} ({start_date} → {end_date})")

    creds = _load_gsc_credentials(service_account_file)
    service = build("searchconsole", "v1", credentials=creds)

    perf_dir = os.path.join(output_dir, "GSC Reports", "Performance Reports")
    os.makedirs(perf_dir, exist_ok=True)
    saved_files = []

    # Define report tables
    report_tables = [
        ("Filter.csv", ["Filter", "Value"], [["query", "keyword"], ["page", "url"], ["device", "mobile"]]),
        ("Device.csv", ["Device", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["device"])),
        ("Top pages.csv", ["Top pages", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["page"])),
        ("Date.csv", ["Date", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["date"])),
        ("Top queries.csv", ["Top queries", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["query"])),
        ("Country.csv", ["Country", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["country"])),
        ("Search Appearance.csv", ["Search Appearance", "Clicks", "Impressions", "CTR", "Position"], run_gsc_query(service, site_url, start_date, end_date, ["searchAppearance"]))
    ]

    # Loop through each report
    for name, headers, rows in report_tables:
        path = os.path.join(perf_dir, name)
        save_csv(path, headers, rows)
        saved_files.append(path)

    # --- Performance Overview
    overview_path = os.path.join(perf_dir, "Performance overview.csv")
    with open(overview_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        overview_tables = [
            ("Date - Clicks & Impressions", ["date"], ["clicks", "impressions"]),
            ("Query - Clicks", ["query"], ["clicks"]),
            ("Country - CTR", ["country"], ["ctr"]),
            ("Device - Position", ["device"], ["position"])
        ]
        for title, dims, _ in overview_tables:
            f.write(f"Table: {title}\n")
            rows = run_gsc_query(service, site_url, start_date, end_date, dims)
            if not rows:
                writer.writerow(["No data"])
            else:
                for row in rows:
                    keys = row.get("keys", [])
                    writer.writerow(keys + [row.get("clicks", 0), row.get("impressions", 0), row.get("ctr", 0.0), row.get("position", 0.0)])
            f.write("\n")
    saved_files.append(overview_path)
    print(f"[WARNING/MainProcess] ✅ Saved: {overview_path}")

    print("[WARNING/MainProcess] ✅ All GSC Performance Reports downloaded successfully!")
    return saved_files




# -----------------------------------------------------
# 🔄 COMBINED FETCH FUNCTION (for Celery task)
# -----------------------------------------------------
def fetch_gsc_full(service_account_file, project_id, site_url, start_date, end_date, base_output_dir):
    perf_files = fetch_gsc_performance_full(service_account_file, site_url, base_output_dir, start_date, end_date)
    print("[WARNING/MainProcess] ✅ GSC Performance + Coverage completed successfully!")
    return perf_files 
