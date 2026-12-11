import pytest
from fastapi.testclient import TestClient

from app.db import make_engine
from app.main import create_app


@pytest.fixture
def engine(tmp_path):
    # A fresh SQLite file per test: real persistence, no state shared between tests.
    eng = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    yield eng
    eng.dispose()


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c
