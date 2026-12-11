import pytest
from sqlalchemy import Column, ForeignKey, Integer, MetaData, Table, insert
from sqlalchemy.exc import IntegrityError


def test_sqlite_enforces_foreign_keys(engine):
    meta = MetaData()
    Table("parents", meta, Column("id", Integer, primary_key=True))
    kids = Table(
        "kids",
        meta,
        Column("id", Integer, primary_key=True),
        Column("parent_id", ForeignKey("parents.id"), nullable=False),
    )
    meta.create_all(engine)

    with pytest.raises(IntegrityError), engine.begin() as c:
        c.execute(insert(kids).values(id=1, parent_id=999))
