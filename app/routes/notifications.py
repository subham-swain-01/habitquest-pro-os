from fastapi import APIRouter, Depends, HTTPException, status

from app.database import db_session
from app.notifier import get_smtp_config, is_smtp_configured, send_routine_reminder
from app.security import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("/status")
def notification_status(current_user: dict = Depends(get_current_user)):
    smtp_email, _ = get_smtp_config()
    return {
        "smtp_configured": is_smtp_configured(),
        "sender_email": smtp_email if smtp_email else None,
        "recipient_email": current_user["email"],
        "email_reminders_enabled": bool(current_user.get("email_reminders_enabled", 0)),
    }


@router.post("/test-email")
def test_email_notification(current_user: dict = Depends(get_current_user)):
    if not is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gmail SMTP is not configured. Set HQ_SMTP_EMAIL and HQ_SMTP_PASSWORD in PowerShell before running python run.py.",
        )

    ok, msg = send_routine_reminder(
        to_email=current_user["email"],
        user_name=current_user["name"],
        routine_title="Test Reminder",
        category="Focus",
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=msg)
    return {"sent": True, "message": f"Test email sent to {current_user['email']}"}
