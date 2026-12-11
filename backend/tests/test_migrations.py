from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext

from app.db import Base, make_engine

INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def test_migrations_build_exactly_the_model_schema(tmp_path):
    # The app runs on migrations while the other tests use create_all, so this is
    # what proves the two produce the same schema.
    url = f"sqlite:///{tmp_path / 'migrated.db'}"
    cfg = Config(str(INI))
    cfg.attributes["url"] = url

    command.upgrade(cfg, "head")

    with make_engine(url).connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        assert compare_metadata(ctx, Base.metadata) == []
