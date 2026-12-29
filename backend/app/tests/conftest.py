import re
from pathlib import Path
from typing import Dict, List

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.services.email_service import email_service


@pytest.fixture()
def test_db(tmp_path: Path):
    db_file = tmp_path / "test_expense_tracker.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk_pragma(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    yield TestingSessionLocal
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture()
def temp_media_root(tmp_path: Path, monkeypatch):
    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "media_root", str(media_dir))
    return media_dir


@pytest.fixture()
def sent_emails(monkeypatch) -> List[Dict[str, str]]:
    outbox: List[Dict[str, str]] = []

    def _capture_send(to_email: str, subject: str, text_body: str, html_body: str):
        token_match = re.search(r"token=([A-Za-z0-9_\-]+)", text_body)
        outbox.append(
            {
                "to": to_email,
                "subject": subject,
                "text": text_body,
                "html": html_body,
                "token": token_match.group(1) if token_match else "",
            }
        )

    monkeypatch.setattr(email_service, "send_email", _capture_send)
    return outbox


@pytest.fixture()
def client(test_db, temp_media_root, sent_emails):
    with TestClient(app) as c:
        yield c


def register_and_verify_user(
    client: TestClient,
    sent_emails: List[Dict[str, str]],
    *,
    full_name: str = "Test User",
    email: str = "test@example.com",
    password: str = "StrongPass1!",
):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )
    assert res.status_code == 201, res.text
    verify_token = sent_emails[-1]["token"]
    assert verify_token
    vres = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert vres.status_code == 200, vres.text

    lres = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert lres.status_code == 200, lres.text
    return lres.json()
