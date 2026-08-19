from datetime import date
from pydantic import BaseModel, Field, field_validator

class DowntimeCreate(BaseModel):
    event_date: date | None = Field(default=None, description="Calendar date of the downtime event. For Night shift, use the shift start date.")
    reason: str = Field(min_length=1, max_length=200)
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    duration_minutes: int = Field(gt=0, le=1440)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("reason")
    @classmethod
    def reason_not_blank(cls, value):
        if not value.strip():
            raise ValueError("reason must not be empty")
        return value.strip()

class DowntimeOut(BaseModel):
    id: int
    line_id: int
    date: date
    reason: str
    start_time: str
    duration_minutes: int
    shift: str
    status: str
    notes: str | None = None

    model_config = {"from_attributes": True}
