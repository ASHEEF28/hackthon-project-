import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schemas.reports import ReportCreate

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_report_create_validation_accepts_valid_and_rejects_bad_inputs():
    valid = ReportCreate(
        type="lost",
        category="backpack",
        zone="Cafeteria",
        lat=17.44,
        lng=78.35,
        event_time="2026-12-10T13:30:00Z",
        distinctive_features=[" red keychain ", ""],
    )
    assert valid.distinctive_features == ["red keychain"]

    with pytest.raises(ValidationError):
        ReportCreate(
            type="stolen",  # invalid literal
            category="backpack",
            zone="Cafeteria",
            event_time="2026-12-10T13:30:00Z",
        )

    with pytest.raises(ValidationError):
        ReportCreate(
            type="lost",
            category="   ",
            zone="Cafeteria",
            event_time="2026-12-10T13:30:00Z",
        )

    with pytest.raises(ValidationError):
        ReportCreate(
            type="found",
            category="wallet",
            zone="Library",
            lat=120.0,  # out of latitude range
            lng=78.35,
            event_time="2026-12-10T13:30:00Z",
        )


def test_public_board_redacts_private_details():
    resp = client.get("/api/reports/public")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 3
    for item in items:
        assert "private_details" not in item


def test_vision_analyse_caches_identical_requests():
    r1 = client.post(
        "/api/vision/analyse",
        data={"description": "Navy blue Wildcraft backpack with red keychain and CSE 2026"},
    )
    assert r1.status_code == 200
    body1 = r1.json()
    assert body1["category"] == "backpack"
    assert body1["brand"] == "Wildcraft"
    assert body1["cached"] is False

    r2 = client.post(
        "/api/vision/analyse",
        data={"description": "Navy blue Wildcraft backpack with red keychain and CSE 2026"},
    )
    assert r2.status_code == 200
    assert r2.json()["cached"] is True


def test_report_submission_triggers_matching_pipeline():
    token = _login("owner@khojai.demo")
    resp = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "type": "lost",
            "category": "earbuds",
            "colour": "white",
            "brand": "Apple",
            "ocr_text": "AIRPODS PRO",
            "distinctive_features": ["scratched charging case", "blue silicone sleeve"],
            "description": "Lost white Apple AirPods Pro near Auditorium Gate B",
            "zone": "Auditorium Gate B",
            "lat": 17.4410,
            "lng": 78.3489,
            "event_time": "2026-12-10T10:50:00Z",
            "private_details": {"engraving": "M.K. 07"},
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert len(data["matches"]) >= 1
    assert len(data["agent_timeline"]) == 6
