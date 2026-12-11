from fastapi import APIRouter

from app.deps import AdminUser, Db, Now
from app.schemas.event import EventIn, EventOut
from app.services import events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=201, response_model=EventOut)
def create(body: EventIn, db: Db, now: Now, _: AdminUser):
    return events.create(db, body, now)
