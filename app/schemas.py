from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator

CategoryType = Literal["Health", "Focus", "Mindset", "Personal"]


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    email: str = Field(..., min_length=4, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Please enter a valid email address")
        return v


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=120)
    password: str = Field(..., min_length=1, max_length=128)


class UserSettingsUpdate(BaseModel):
    theme: Optional[Literal["dark", "light"]] = None
    notifications_enabled: Optional[bool] = None
    email_reminders_enabled: Optional[bool] = None
    default_reminder_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")


class RoutineCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    category: CategoryType = "Focus"
    target_days_per_week: int = Field(default=5, ge=1, le=7)
    reminder_time: str = Field(default="", max_length=5)
    notes: str = Field(default="", max_length=300)


class RoutineUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    category: Optional[CategoryType] = None
    target_days_per_week: Optional[int] = Field(default=None, ge=1, le=7)
    reminder_time: Optional[str] = Field(default=None, max_length=5)
    notes: Optional[str] = Field(default=None, max_length=300)


class CheckinToggleRequest(BaseModel):
    routine_id: int
    checkin_date: Optional[str] = None  # YYYY-MM-DD, defaults to today


class ImportRoutineItem(BaseModel):
    title: str
    category: CategoryType = "Focus"
    target_days_per_week: int = Field(default=5, ge=1, le=7)
    reminder_time: str = ""
    notes: str = ""
    checkins: List[str] = Field(default_factory=list)


class ImportJSONPayload(BaseModel):
    routines: List[ImportRoutineItem]
    replace_existing: bool = False
