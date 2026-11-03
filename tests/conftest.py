import os

os.environ.setdefault("APP_ENVIRONMENT", "test")
os.environ.setdefault("APP_DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("APP_DEVELOPMENT_AUTH_TOKEN", "test-admin-token")
os.environ.setdefault("APP_DEVELOPMENT_ADVISOR_TOKEN", "test-advisor-token")
os.environ.setdefault("APP_TENANT_SLUG", "aster-living")
os.environ.setdefault("APP_LOCAL_INSECURE_COOKIE", "true")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.seed import seed_foundation


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    seed_foundation()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin_headers():
    return {"Authorization": "Bearer test-admin-token", "X-Request-ID": "test-request"}

