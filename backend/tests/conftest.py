
import os
import pytest
from fastapi.testclient import TestClient

# Use PostgreSQL for tests.
os.environ["DATABASE_URL"] = (
    "postgresql+psycopg://clinic_user:clinic_password@localhost:5432/clinic_booking_test"
)
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough"

from app.main import app
from app.database import Base, engine


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestClient(app) as c:
        yield c

    Base.metadata.drop_all(bind=engine)
