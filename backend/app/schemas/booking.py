from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.models import BookingStatus, Category
from app.schemas.common import Price, StrictIn


# Strict: "2", 1.5 and true are not ticket counts. The cap matches the per-event seat cap
# and keeps absurd values from overflowing the database integer.
Count = Annotated[StrictInt, Field(ge=1, le=100_000)]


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
