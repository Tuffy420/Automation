# main.py
import os
from datetime import date, timedelta
from dotenv import load_dotenv
from ga4_utils import fetch_ga4_full
from gsc_utils import fetch_gsc_full
from send_email import send_email
from fastapi import FastAPI
from tasks import fetch_and_email_report
load_dotenv()
app = FastAPI(title="SEO Report API")

SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account2.json")
GA4_PROPERTY_ID = os.getenv("GA4_PROPERTY_ID")
GSC_SITE_URL = os.getenv("GSC_SITE_URL")
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_once_and_return_files():
    today = date.today()

    # GA4: 7-day window ending yesterday
    ga4_end = today - timedelta(days=1)
    ga4_start = ga4_end - timedelta(days=6)

    # GSC: 7-day window ending 2 days ago
    gsc_end = today - timedelta(days=2)
    gsc_start = gsc_end - timedelta(days=6)

    ga4_files = fetch_ga4_full(
        SERVICE_ACCOUNT_FILE, GA4_PROPERTY_ID, OUTPUT_DIR,
        start_date=ga4_start.isoformat(), end_date=ga4_end.isoformat()
    )
    gsc_files = fetch_gsc_full(
        SERVICE_ACCOUNT_FILE, project_id=None, site_url=GSC_SITE_URL,
        start_date=gsc_start.isoformat(), end_date=gsc_end.isoformat(),
        output_dir=OUTPUT_DIR
    )

    return ga4_files + gsc_files


def run_and_email():
    print("Fetching GA4 + GSC data...")
    files = run_once_and_return_files()
    print("Files generated:", files)

    subject = "Weekly SEO Report"
    body = "<p>Attached are the latest GA4 and GSC reports.</p>"

    # Send via SendGrid
    send_email(subject, body, files)


if __name__ == "__main__":
    run_and_email()
    print("✅ Manual run completed!")


@app.get("/run-report")
def run_report():
    fetch_and_email_report.delay()  # triggers async task
    return {"message": "SEO report task triggered asynchronously!"}

@app.get("/")
def read_root():
    return {"message": "SEO report service running."}