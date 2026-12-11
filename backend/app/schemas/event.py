from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models import Category
from app.schemas.common import Price, StrictIn


class EventIn(StrictIn):
    code: str
    name: str
    venue: str
    category: Category
    starts_at: datetime
    price: Decimal
    seats_available: int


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
