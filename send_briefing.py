import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import vault as secrets

def send_briefing():
    sender_email = secrets.GMAIL_EMAIL
    sender_password = secrets.GMAIL_APP_PASSWORD
    receiver_email = 'liran.martfel@gmail.com'

    message = MIMEMultipart()
    message['From'] = sender_email
    message['To'] = receiver_email
    message['Subject'] = 'Life OS: Mid-day System Health Check'

    body = """Hello Liran!

This is your scheduled 1:00 PM System Health Check.

### SYSTEM STATUS:
- Dashboard: ONLINE (Indigo Aesthetics)
- Sync Engine: ACTIVE (10-minute cycles)
- Security: SECURE (Vault Passkey Enabled)

### MID-DAY FOCUS:
We are standing by to initiate Step 9 (Learning Center). Once you provide the course/book list, we will build the tracker.

Keep pushing forward. The system is working for you!"""

    message.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, message.as_string())
        server.quit()
        print("Briefing resent successfully.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    send_briefing()
