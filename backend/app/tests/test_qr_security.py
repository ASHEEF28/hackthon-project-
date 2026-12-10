from fastapi.testclient import TestClient

from app.main import app
from app.services.qr_service import QRService

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_qr_token_validates():
    service = QRService()
    token = service.create_token("match-123")

    result = service.validate_token(token)

    assert result["valid"] is True
    assert result["match_id"] == "match-123"


def test_tampered_qr_token_fails():
    service = QRService()
    token = service.create_token("match-123")
    tampered = token.replace("match-123", "match-999")

    result = service.validate_token(tampered)

    assert result["valid"] is False


def test_expired_and_malformed_tokens_fail():
    service = QRService()
    expired = service.create_token("match-123", expires_in_seconds=-10)
    assert service.validate_token(expired)["valid"] is False
    assert service.validate_token("bad-format")["valid"] is False

    png = service.generate_qr_png("match-123:payload")
    assert png.startswith(b"\x89PNG")


def test_admin_scan_enforces_role_and_one_time_use():
    owner_token = _login("owner@khojai.demo")
    admin_token = _login("admin@khojai.demo")

    # Complete verification first to mint a valid handover token
    match_id = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
    verify_resp = client.post(
        f"/api/verification/{match_id}/submit",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "answers": [
                {"index": 0, "answer": "USB drive"},
                {"index": 1, "answer": "CSE 2026"},
                {"index": 2, "answer": "red Hot Wheels car"},
            ]
        },
    )
    assert verify_resp.status_code == 200
    qr_token = verify_resp.json()["handover_token"]
    assert qr_token

    # Anonymous user rejected (401)
    anon_scan = client.post("/api/admin/scan", json={"token": qr_token})
    assert anon_scan.status_code == 401

    # Non-admin user rejected (403)
    user_scan = client.post(
        "/api/admin/scan",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"token": qr_token},
    )
    assert user_scan.status_code == 403

    # Admin scan succeeds once
    ok_scan = client.post(
        "/api/admin/scan",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"token": qr_token},
    )
    assert ok_scan.status_code == 200
    assert ok_scan.json()["status"] == "returned"

    # Re-scanning the same one-time token fails
    replay_scan = client.post(
        "/api/admin/scan",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"token": qr_token},
    )
    assert replay_scan.status_code == 400
