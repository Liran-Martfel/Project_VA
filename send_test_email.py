import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import vault as secrets

def send_test_email():
    sender_email = secrets.GMAIL_EMAIL
    sender_password = secrets.GMAIL_APP_PASSWORD
    receiver_email = "liran.martfel@gmail.com"
    
    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = receiver_email
    message["Subject"] = "test test"
    
    body = "test test"
    message.attach(MIMEText(body, "plain"))
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, receiver_email, message.as_string())
        print("Email sent successfully!")
    except Exception as e:
        print(f"Error sending email: {e}")

if __name__ == "__main__":
    send_test_email()
