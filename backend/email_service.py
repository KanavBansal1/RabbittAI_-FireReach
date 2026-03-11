"""
FireReach – Email Service
Sends emails via Gmail SMTP when credentials are available,
otherwise simulates sending.
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()


def send_email(recipient: str, subject: str, body: str) -> dict:
    """
    Send an email via Gmail SMTP if credentials exist,
    otherwise return a simulated success response.
    """
    smtp_email = os.getenv("SMTP_EMAIL", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()

    if smtp_email and smtp_password:
        try:
            msg = MIMEMultipart()
            msg["From"] = smtp_email
            msg["To"] = recipient
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(smtp_email, smtp_password)
                server.send_message(msg)

            return {
                "status": "email_sent",
                "detail": f"Email delivered to {recipient} via Gmail SMTP.",
            }
        except Exception as e:
            return {
                "status": "email_simulated",
                "detail": f"SMTP failed ({e}). Email simulated instead.",
            }
    else:
        return {
            "status": "email_simulated",
            "detail": (
                "No SMTP credentials configured. "
                f"Email to {recipient} simulated successfully."
            ),
        }
