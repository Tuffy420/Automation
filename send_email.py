import os
import zipfile
from datetime import date
import base64
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition

def zip_folder(input_folder, output_zip):
    """Zip a folder and all its files safely."""
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(input_folder):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, input_folder)
                z.write(file_path, arcname)
    print(f"📦 Zipped folder → {output_zip}")


def send_email(subject, body, base_output_dir):
    """
    Fix: Only zip existing folders.
    Fix: Include GA4 + GSC zips only if present.
    Fix: Prevent empty zip files.
    """

    date_str = date.today().isoformat()

    # 🔍 Detect folders that actually exist
    ga4_folders = []
    gsc_folder = None

    for item in os.listdir(base_output_dir):
        full_path = os.path.join(base_output_dir, item)

        if os.path.isdir(full_path):

            # GA4 folders begin with something like "Drive sales", "Generate leads", etc.
            if item.lower() != "gsc reports":
                ga4_folders.append(full_path)

            # GSC folder identified
            if item.lower() == "gsc reports":
                gsc_folder = full_path

    # -----------------------------------------------------
    # 1️⃣ ZIP GA4 FOLDERS
    # -----------------------------------------------------
    ga4_zip = os.path.join(base_output_dir, f"GA4_reports_{date_str}.zip")

    with zipfile.ZipFile(ga4_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in ga4_folders:
            for root, _, files in os.walk(folder):
                for file in files:
                    fp = os.path.join(root, file)
                    arc = os.path.relpath(fp, base_output_dir)
                    z.write(fp, arc)

    print(f"📦 GA4 zipped → {ga4_zip}")

    # -----------------------------------------------------
    # 2️⃣ ZIP GSC FOLDER (if exists)
    # -----------------------------------------------------
    gsc_zip = os.path.join(base_output_dir, f"GSC_reports_{date_str}.zip")

    if gsc_folder:
        zip_folder(gsc_folder, gsc_zip)
    else:
        print("⚠ No GSC folder found — skipping.")

    # -----------------------------------------------------
    # 3️⃣ ZIP FINAL OUTPUT
    # -----------------------------------------------------
    final_zip_path = os.path.join(base_output_dir, f"final_output_{date_str}.zip")

    with zipfile.ZipFile(final_zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        if os.path.exists(ga4_zip):
            z.write(ga4_zip, os.path.basename(ga4_zip))

        if gsc_folder and os.path.exists(gsc_zip):
            z.write(gsc_zip, os.path.basename(gsc_zip))

    print(f"🎉 FINAL ZIP → {final_zip_path}")

    # -----------------------------------------------------
    # 4️⃣ SEND EMAIL
    # -----------------------------------------------------
    message = Mail(
        from_email=os.getenv("EMAIL_SENDER"),
        to_emails=os.getenv("EMAIL_RECIPIENTS").split(","),
        subject=subject,
        html_content=body
    )

    with open(final_zip_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    attachment = Attachment(
        FileContent(encoded),
        FileName(os.path.basename(final_zip_path)),
        FileType("application/zip"),
        Disposition("attachment")
    )

    message.add_attachment(attachment)

    try:
        sg = SendGridAPIClient(os.getenv("SENDGRID_API_KEY"))
        resp = sg.send(message)
        print(f"📨 Email sent → {resp.status_code}")
    except Exception as e:
        print("❌ Email Error:", e)