from fastapi import APIRouter

from app.deps import CurrentUser, Db, Now
from app.schemas.booking import BookIn, BookingOut
from app.services import bookings

router = APIRouter(prefix="/api", tags=["bookings"])


@router.post("/events/{event_id}/book", status_code=201, response_model=BookingOut)
def book(event_id: int, body: BookIn, db: Db, now: Now, user: CurrentUser):
    return bookings.book(db, user, event_id, body.tickets, now)


@router.get("/bookings/me", response_model=list[BookingOut])
def mine(db: Db, now: Now, user: CurrentUser):
    return bookings.mine(db, user, now)
