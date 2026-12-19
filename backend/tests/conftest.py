import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.database import Base, get_engine, get_session_factory, reset_engine
from app.main import app
from seed_demo_data import seed_database


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_resqcorridor.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    monkeypatch.setenv("OSRM_BASE_URL", "")
    monkeypatch.setenv("CORRIDOR_RADIUS_METERS", "600")
    get_settings.cache_clear()
    reset_engine()

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    session_local = get_session_factory()
    with session_local() as db:
        seed_database(db, allow_osrm_network=False)

    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    get_settings.cache_clear()


def login_as(client: TestClient, username: str, password: str = "ResQ@123") -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
