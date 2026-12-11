from logging.config import fileConfig

from alembic import context

import app.models  # noqa: F401  registers every table on Base.metadata
from app.config import Settings
from app.db import Base, make_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    # Tests pass an explicit URL; everything else reads DATABASE_URL like the app does.
    return config.attributes.get("url") or Settings().database_url


def _options(url: str) -> dict:
    # SQLite can't ALTER most columns in place; batch mode rebuilds the table instead.
    return {
        "target_metadata": target_metadata,
        "render_as_batch": url.startswith("sqlite"),
        "compare_type": True,
    }


def run_migrations_offline() -> None:
    url = _url()
    context.configure(url=url, literal_binds=True, **_options(url))
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    url = _url()
    with make_engine(url).connect() as conn:
        context.configure(connection=conn, **_options(url))
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
