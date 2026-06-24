import sys
import datetime
import os

# Add scripts directory to path
sys.path.insert(0, os.path.abspath('services/governance-gateway/scripts'))
from pv_email_alerter import send_alert_email

# Send a direct test email
send_alert_email('TEST-REQ-123', str(datetime.datetime.now()), '{"test": "This is a direct test email!"}')
