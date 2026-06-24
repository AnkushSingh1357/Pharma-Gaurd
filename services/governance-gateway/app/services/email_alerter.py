import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), ".env"))
except ImportError:
    pass

SMTP_SERVER = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SENDER_EMAIL = os.environ.get("SMTP_EMAIL")
SENDER_PASSWORD = os.environ.get("SMTP_PASSWORD")
RECEIVER_EMAIL = os.environ.get("SMTP_RECEIVER", SENDER_EMAIL)

def send_alert_email(request_id, timestamp, payload_json):
    import json
    try:
        payload_dict = json.loads(payload_json)
        ae_details = payload_dict.get("adverse_event_details") or {}
    except Exception:
        ae_details = {}

    patient = ae_details.get("patient", "Unknown")
    reporter = ae_details.get("reporter", "Unknown")
    drug = ae_details.get("drug", "Unknown")
    event_desc = ae_details.get("event_description", "Unknown")

    msg = EmailMessage()
    msg['Subject'] = f"🚨 URGENT: Adverse Event Detected (Req: {request_id[:8]})"
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECEIVER_EMAIL

    body = f"""
    PHARMACOVIGILANCE SAFETY ALERT
    -----------------------------------
    Timestamp: {timestamp}
    Request ID: {request_id}
    
    The AI system has flagged a potential Adverse Event in a recent user interaction.
    
    FDA 4 Minimum Criteria Extraction:
    [ ] 1. Identifiable Patient: {patient}
    [ ] 2. Identifiable Reporter: {reporter}
    [ ] 3. Suspect Drug: {drug}
    [ ] 4. Adverse Event: {event_desc}
    
    Please review the logs immediately.
    
    The raw payload data has been attached to this email for ingestion into your incident tracking systems.
    """
    if not SENDER_EMAIL or not SENDER_PASSWORD:
        print("CRITICAL SECURITY ERROR: SMTP_EMAIL or SMTP_PASSWORD missing from environment variables.")
        return

    msg.set_content(body)

    # Attach the payload as a JSON file directly from memory
    msg.add_attachment(
        payload_json.encode('utf-8'),
        maintype='application',
        subtype='json',
        filename=f"incident_report_{request_id[:8]}.json"
    )

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] SUCCESS: Email successfully sent to {RECEIVER_EMAIL}")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR: Failed to send email: {e}")
