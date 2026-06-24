import os
import time
import smtplib
from email.message import EmailMessage
from datetime import datetime, UTC, timedelta
from sqlalchemy import create_engine, text
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"))
except ImportError:
    pass

# --- CONFIGURATION ---
# Replace these with your personal email settings before running!
# For Gmail, you MUST use an "App Password", not your normal account password.
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = os.environ.get("SMTP_EMAIL", "ankushsinghh1357@gmail.com")
SENDER_PASSWORD = os.environ.get("SMTP_PASSWORD", "jumy ayac yqwo olbh")
RECEIVER_EMAIL = SENDER_EMAIL  # Send it to yourself

# Load your Governance Gateway Database
DB_URL = os.environ.get("DATABASE_URL") or os.environ.get("AKS_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/gateway_db")
if DB_URL.startswith("postgresql+psycopg://"):
    DB_URL = DB_URL.replace("postgresql+psycopg://", "postgresql://")

def send_alert_email(request_id, timestamp, payload_json):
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
    Please review the logs immediately.
    
    Raw Payload Data:
    {payload_json}
    """
    msg.set_content(body)

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] SUCCESS: Email successfully sent to {RECEIVER_EMAIL}")
    except Exception as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ERROR: Failed to send email: {e}")

def poll_database():
    print(f"Starting PV Safety Desk Poller. Checking database every 10 seconds...")
    print(f"Alerts will be sent to: {RECEIVER_EMAIL}\n")
    
    engine = create_engine(DB_URL)
    
    # Track the last time we checked so we don't send duplicate emails
    last_checked = datetime.now(UTC) - timedelta(minutes=1)

    while True:
        try:
            with engine.connect() as conn:
                query = text("""
                    SELECT audit_id, timestamp, payload 
                    FROM audit_logs 
                    WHERE adverse_event_flagged = true 
                    AND timestamp > :last_checked
                    ORDER BY timestamp ASC
                """)
                results = conn.execute(query, {"last_checked": last_checked}).fetchall()

                for row in results:
                    print(f"\n🚨 NEW ADVERSE EVENT DETECTED! (Audit ID: {row[0]})")
                    print("Initiating email alert sequence...")
                    send_alert_email(row[0], row[1], row[2])
                    
                    # Update our tracker to the most recent alert
                    if row[1] > last_checked:
                        last_checked = row[1]

        except Exception as e:
            print(f"Database error: {e}")

        # Wait 10 seconds before checking again
        time.sleep(10)

if __name__ == "__main__":
    poll_database()
