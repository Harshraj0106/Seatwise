"""Admin tooling. Admins can't self-register, so this is how the first one is made.

    python -m app.cli create-admin --email admin@example.com --name "Site Admin"
    python -m app.cli seed

The password comes from ADMIN_PASSWORD or a hidden prompt, never a CLI flag
(flags end up in shell history).
"""

import argparse
import os
import sys
from datetime import UTC, datetime, time, timedelta, timezone
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine
from app.errors import Conflict
from app.models import Role
from app.schemas.auth import RegisterIn
from app.schemas.event import EventIn
from app.services import auth, events

IST = timezone(timedelta(hours=5, minutes=30))

# Invented acts at real venues. (code, name, venue, category, days ahead, IST start, price, seats)
# Includes a sold-out show, a free event and one nearly full so every UI state has demo data.
DEMO_EVENTS = [
    ("MONSOON-DEL", "Monsoon Strings Live", "Jawaharlal Nehru Stadium, Delhi", "concert", 12, "19:00", 2499, 1200),
    ("SUNDOWNER-GOA", "Sundowner Beach Festival", "Vagator Beach, Goa", "concert", 20, "16:00", 3999, 5000),
    ("INDIE-BLR", "Indie Nights: Paper Kites Collective", "Phoenix Arena, Bengaluru", "concert", 5, "20:00", 1499, 0),
    ("PYBHARAT", "Python Bharat Conf", "NIMHANS Convention Centre, Bengaluru", "conference", 30, "09:30", 1800, 800),
    ("DATA-SUMMIT", "Data Engineering Summit", "Jio World Convention Centre, Mumbai", "conference", 18, "10:00", 4500, 350),
    ("BUILDDAY-HYD", "Build Day Hyderabad", "HICC, Hyderabad", "conference", 9, "09:00", 0, 600),
    ("T20-FINAL", "City T20 League Final", "Narendra Modi Stadium, Ahmedabad", "sports", 40, "19:30", 3500, 3),
    ("DERBY-KOL", "Kolkata Football Derby", "Salt Lake Stadium, Kolkata", "sports", 7, "19:30", 699, 4000),
    ("KABADDI-PUNE", "Kabaddi Night: Pune vs Jaipur", "Balewadi Sports Complex, Pune", "sports", 14, "20:00", 499, 900),
    ("HAMLET-MUM", "Hamlet", "Prithvi Theatre, Mumbai", "theatre", 4, "19:30", 750, 200),
    ("EK-SHAAM-DEL", "Ek Shaam Ki Kahani", "Kamani Auditorium, Delhi", "theatre", 25, "19:00", 900, 350),
    ("LOST-RAGA", "The Lost Raga: A Musical", "NCPA, Mumbai", "theatre", 33, "19:30", 2500, 400),
]


def create_admin(args, settings: Settings) -> int:
    with Session(make_engine(settings.database_url)) as db:
        if auth.promote(db, args.email):
            print(f"Promoted {args.email.lower()} to admin")
            return 0

        password = os.environ.get("ADMIN_PASSWORD") or getpass("Password: ")
        try:
            data = RegisterIn(email=args.email, name=args.name, password=password)
        except ValidationError as e:
            for err in e.errors():
                print(f"{err['loc'][0]}: {err['msg']}", file=sys.stderr)
            return 1

        user = auth.register(db, data, settings, role=Role.admin)
        print(f"Created admin {user.email}")
        return 0


def seed(settings: Settings) -> int:
    now = datetime.now(UTC)
    added = 0
    with Session(make_engine(settings.database_url)) as db:
        for code, name, venue, category, days, start, price, seats in DEMO_EVENTS:
            day = (now.astimezone(IST) + timedelta(days=days)).date()
            starts_at = datetime.combine(day, time.fromisoformat(start), IST)
            data = EventIn(
                code=code, name=name, venue=venue, category=category,
                starts_at=starts_at, price=price, seats_available=seats,
            )
            try:
                events.create(db, data, now)
                added += 1
            except Conflict:
                pass  # already seeded
    print(f"Seeded {added} events")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    admin = sub.add_parser("create-admin", help="create an admin, or promote an existing user")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", help="required when creating a new account")

    sub.add_parser("seed", help="add demo events (safe to run more than once)")

    args = parser.parse_args(argv)
    if args.command == "seed":
        return seed(Settings())
    return create_admin(args, Settings())


if __name__ == "__main__":
    sys.exit(main())
