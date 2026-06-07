"""Shared fixtures for all tests."""
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Must set before importing app modules
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SAFE_MODE"] = "true"
os.environ["DRY_RUN"] = "true"

from loaded_plate_ops.app.db.models import Base
from loaded_plate_ops.app.db.database import reset_engine
from loaded_plate_ops.app.config import reset_settings

@pytest.fixture(autouse=True)
def reset_app_state():
    reset_settings()
    reset_engine()
    yield
    reset_settings()
    reset_engine()

@pytest.fixture
def engine():
    from loaded_plate_ops.app.db.database import _get_engine, init_db
    init_db()
    return _get_engine()

@pytest.fixture
def session(engine):
    from sqlalchemy.orm import Session
    with Session(engine) as s:
        yield s
        s.rollback()

@pytest.fixture
def seeded_session(session):
    from loaded_plate_ops.app.db.seed import seed_demo_data
    seed_demo_data(session)
    session.commit()
    return session
