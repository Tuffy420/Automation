import os
from datetime import date, timedelta
from dotenv import load_dotenv
from celery_app import celery_app
from ga4_utils import fetch_ga4_full
from gsc_utils import fetch_gsc_full   # enable if you want GSC too
from send_email import send_email

load_dotenv()

SERVICE_ACCOUNT_FILE = os.getenv("SERVICE_ACCOUNT_FILE", "service_account.json")
GA4_PROPERTY_ID = os.getenv("GA4_PROPERTY_ID")
GSC_SITE_URL = os.getenv("GSC_SITE_URL")
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


@celery_app.task(name="tasks.fetch_and_email_report")
def fetch_and_email_report():
    """
    1) Fetch GA4 CSVs (and optionally GSC)
    2) Zip each report folder + create master ZIP (handled inside send_email)
    3) Send master ZIP via SendGrid
    """
    try:
        today = date.today()
        ga4_end = today - timedelta(days=1)
        ga4_start = ga4_end - timedelta(days=6)

        ga4_files = fetch_ga4_full(
            SERVICE_ACCOUNT_FILE,
            GA4_PROPERTY_ID,
            OUTPUT_DIR,
            start_date=ga4_start.isoformat(),
            end_date=ga4_end.isoformat()
        )

        
        gsc_end = today - timedelta(days=2)
        gsc_start = gsc_end - timedelta(days=6)
        gsc_files = fetch_gsc_full(
            SERVICE_ACCOUNT_FILE,
            project_id=None,
            site_url=GSC_SITE_URL,
            start_date=gsc_start.isoformat(),
            end_date=gsc_end.isoformat(),
            base_output_dir=OUTPUT_DIR
        )

        # --- Email subject/body ---
        subject = "📊 GA4 & GSC Report"
        body = (
            f"<p>Attached is the complete set of GA4 & GSC analytics reports for "
            f"{ga4_start.isoformat()} → {ga4_end.isoformat()}.</p>"
        )

        # --- send_email expects base_output_dir (previous bug was using undefined output_dir) ---
        send_email(subject=subject, body=body, base_output_dir=OUTPUT_DIR)

        # Return some metadata so Celery logs something useful
        return {
            "status": "success",
            "ga4_files_count": len(ga4_files,gsc_files),
            "output_dir": OUTPUT_DIR,
            "date_range": f"{ga4_start.isoformat()} to {ga4_end.isoformat()}"
        }

    except Exception as exc:
        # Important: return/raise depending on your Celery error-handling needs
        print("Error in fetch_and_email_report:", exc)
        return {"status": "error", "error": str(exc)}
