from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, Field, StrictInt, StringConstraints

from app.models import Category
from app.schemas.common import Count, Price, StrictIn

# Uppercased so "nh7-pune" and "NH7-PUNE" are the same code for the unique index.
# The pattern allows lowercase because pydantic checks it before applying to_upper.
Code = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9-]{3,20}$")]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Amount = Annotated[Decimal, Field(ge=0, le=1_000_000, decimal_places=2)]
# AwareDatetime rejects inputs without an offset instead of guessing a timezone.
UtcTime = Annotated[AwareDatetime, AfterValidator(lambda d: d.astimezone(UTC))]
# StrictInt: "10", 1.5 and true are not seat counts.
Seats = Annotated[StrictInt, Field(ge=0, le=100_000)]


class EventUpdate(StrictIn):
    """Every editable field. Seats are left out on purpose: a form holding a stale count
    would overwrite seats that bookings took since it was loaded."""

    code: Code
    name: Text
    venue: Text
    category: Category
    starts_at: UtcTime
    price: Amount


class EventIn(EventUpdate):
    seats_available: Seats


class SeatsIn(StrictIn):
    seats: Count


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: Category
    starts_at: datetime
    price: Price
    seats_available: int


# Blank strings from an empty search box count as "no filter".
Term = Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=200), AfterValidator(lambda s: s or None)]


class SearchQuery(BaseModel):
    q: Term = None
    venue: Term = None
    category: Category | None = None
    date_from: UtcTime | None = None
    date_to: UtcTime | None = None
    min_price: Amount | None = None
    max_price: Amount | None = None
