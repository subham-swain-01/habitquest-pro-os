import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional, Tuple


def get_smtp_config() -> Tuple[str, str]:
    email = os.environ.get("HQ_SMTP_EMAIL", "").strip()
    password = os.environ.get("HQ_SMTP_PASSWORD", "").strip().replace(" ", "")
    return email, password


def is_smtp_configured() -> bool:
    email, password = get_smtp_config()
    return bool(email and password)


def send_gmail_email(to_email: str, subject: str, body_text: str, body_html: Optional[str] = None) -> Tuple[bool, str]:
    """Send an email using Gmail SMTP over SSL (port 465) with an App Password."""
    smtp_email, smtp_password = get_smtp_config()
    if not smtp_email or not smtp_password:
        return False, "HQ_SMTP_EMAIL and HQ_SMTP_PASSWORD environment variables are not set."

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"HabitQuest PRO // OS <{smtp_email}>"
    msg["To"] = to_email
    msg.attach(MIMEText(body_text, "plain", "utf-8"))
    if body_html:
        msg.attach(MIMEText(body_html, "html", "utf-8"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(smtp_email, smtp_password)
            server.sendmail(smtp_email, [to_email], msg.as_string())
        return True, "Email sent successfully."
    except smtplib.SMTPAuthenticationError:
        return False, "Gmail authentication failed. Make sure 2-Step Verification is ON and use a 16-character App Password."
    except Exception as exc:
        return False, f"Failed to send email: {exc}"


def send_routine_reminder(to_email: str, user_name: str, routine_title: str, category: str) -> Tuple[bool, str]:
    subject = f"HabitQuest Reminder: {routine_title}"
    body_text = (
        f"Hi {user_name},\n\n"
        f"Time to check in on your routine:\n"
        f"• {routine_title} ({category})\n\n"
        f"Open HabitQuest PRO // OS to log it and keep your streak alive.\n"
    )
    body_html = f"""
    <div style="font-family:Inter,Arial,sans-serif;background:#080b0c;color:#eef3f5;padding:24px;border-radius:12px;">
      <div style="display:inline-block;background:#10d67b;color:#051b11;font-weight:800;padding:4px 10px;border-radius:6px;font-size:12px;letter-spacing:0.06em;">HQ PRO // OS</div>
      <h2 style="margin:16px 0 8px;">Time for: {routine_title}</h2>
      <p style="color:#7e8b94;margin:0 0 16px;">Hi {user_name}, your <strong>{category}</strong> routine hasn't been checked in yet today.</p>
      <p style="color:#10d67b;font-weight:600;margin:0;">Open your local HabitQuest dashboard to log your check-in and protect your streak.</p>
    </div>
    """
    return send_gmail_email(to_email, subject, body_text, body_html)
