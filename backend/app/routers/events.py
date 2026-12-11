from typing import Annotated

from fastapi import APIRouter, Query

from app.deps import AdminUser, CurrentUser, Db, Now
from app.schemas.event import EventIn, EventOut, EventUpdate, SearchQuery, SeatsIn
from app.services import events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", status_code=201, response_model=EventOut)
def create(body: EventIn, db: Db, now: Now, _: AdminUser):
    return events.create(db, body, now)


@router.get("", response_model=list[EventOut])
def upcoming(db: Db, now: Now, _: CurrentUser):
    return events.upcoming(db, now)


# Declared before /{event_id}, otherwise "search" would be parsed as an event id.
@router.get("/search", response_model=list[EventOut])
def search(f: Annotated[SearchQuery, Query()], db: Db, now: Now, _: CurrentUser):
    return events.search(db, f, now)


@router.get("/{event_id}", response_model=EventOut)
def get(event_id: int, db: Db, _: CurrentUser):
    return events.get(db, event_id)


@router.put("/{event_id}", response_model=EventOut)
def update(event_id: int, body: EventUpdate, db: Db, now: Now, _: AdminUser):
    return events.update(db, event_id, body, now)


@router.delete("/{event_id}", status_code=204)
def delete(event_id: int, db: Db, now: Now, _: AdminUser):
    events.delete(db, event_id, now)


@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(event_id: int, body: SeatsIn, db: Db, now: Now, _: AdminUser):
    return events.add_seats(db, event_id, body.seats, now)
