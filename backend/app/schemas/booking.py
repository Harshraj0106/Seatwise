from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import BookingStatus, Category
from app.schemas.common import Count, Price, StrictIn


class BookIn(StrictIn):
    tickets: Count


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: Category
    starts_at: datetime


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event: EventSummary
    tickets: int
    unit_price: Price
    total_price: Price
    status: BookingStatus
    booked_at: datetime
    cancelled_at: datetime | None
    # Worked out on the server so the UI never has to re-implement the cancellation rule.
    can_cancel: bool
