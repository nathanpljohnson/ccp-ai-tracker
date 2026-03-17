import os
import pytest

os.environ.setdefault("DB_PATH", ":memory:")
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("OLLAMA_BASE_URL", "")

# Use a shared file-based temp DB so all connections see same data
import tempfile, pathlib
_tmp = tempfile.mktemp(suffix=".sqlite")
os.environ["DB_PATH"] = _tmp

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app

TEST_ENGINE = create_engine(f"sqlite:///{_tmp}", connect_args={"check_same_thread": False})
TestingSession = sessionmaker(bind=TEST_ENGINE)
Base.metadata.create_all(TEST_ENGINE)

def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="session")
def client():
    return TestClient(app)

@pytest.fixture(scope="session")
def admin_headers():
    return {"x-admin-key": "test-admin-key"}

@pytest.fixture(autouse=True)
def clean_db():
    from app.models import Statement
    db = TestingSession()
    db.query(Statement).delete()
    db.commit()
    db.close()
