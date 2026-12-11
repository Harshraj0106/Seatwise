"""Admin tooling. Admins can't self-register, so this is how the first one is made.

    python -m app.cli create-admin --email admin@example.com --name "Site Admin"

The password comes from ADMIN_PASSWORD or a hidden prompt, never a CLI flag
(flags end up in shell history).
"""

import argparse
import os
import sys
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import make_engine
from app.models import Role
from app.schemas.auth import RegisterIn
from app.services import auth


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    admin = sub.add_parser("create-admin", help="create an admin, or promote an existing user")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", help="required when creating a new account")

    args = parser.parse_args(argv)
    return create_admin(args, Settings())


if __name__ == "__main__":
    sys.exit(main())
