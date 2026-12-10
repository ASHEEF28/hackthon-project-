from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.database import SQLiteStore
from app.main import app
from app.services.matching_service import score_match

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_sqlite_store_persists_across_restarts(tmp_path: Path):
    db_file = tmp_path / "persist_test.db"
    store1 = SQLiteStore(db_path=db_file)
    created = store1.create_report(
        {
            "user_id": "11111111-1111-1111-1111-111111111111",
            "type": "lost",
            "category": "laptop",
            "colour": "silver",
            "brand": "Apple",
            "zone": "Innovation Lab",
            "event_time": "2026-12-10T10:00:00Z",
        }
    )

    # Simulate server restart opening the same SQLite database file
    store1._conn.close()
    store2 = SQLiteStore(db_path=db_file)
    loaded = store2.get_report(created["id"])
    assert loaded is not None
    assert loaded["category"] == "laptop"
    assert loaded["brand"] == "Apple"
    store2._conn.close()


def test_visual_mismatch_does_not_get_fake_high_image_score():
    lost_backpack = {
        "category": "backpack",
        "colour": "navy blue",
        "brand": "Wildcraft",
        "distinctive_features": ["red keychain"],
        "image_url": "lost.jpg",
        "lat": 17.44,
        "lng": 78.35,
        "event_time": datetime(2026, 12, 10, 13, 0, tzinfo=timezone.utc),
    }
    found_bottle = {
        "category": "water bottle",
        "colour": "matte black",
        "brand": "Hydro Flask",
        "distinctive_features": ["dented base"],
        "image_url": "found.jpg",
        "lat": 17.44,
        "lng": 78.35,
        "event_time": datetime(2026, 12, 10, 13, 15, tzinfo=timezone.utc),
    }

    res = score_match(lost_backpack, found_bottle)
    assert res["breakdown"]["image"] < 25
    assert res["score"] < 50


def test_full_end_to_end_recovery_flow_and_demo_reset():
    owner_token = _login("owner@khojai.demo")
    finder_token = _login("finder@khojai.demo")
    admin_token = _login("admin@khojai.demo")

    # 1. Finder logs a new found laptop
    found_resp = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {finder_token}"},
        json={
            "type": "found",
            "category": "laptop",
            "colour": "space grey",
            "brand": "Apple",
            "ocr_text": "MACBOOK M3",
            "distinctive_features": ["carbon skin", "corner dent"],
            "description": "Found space grey MacBook Pro at Student Center.",
            "image_url": "/demo/found-earbuds.svg",
            "zone": "Student Center",
            "lat": 17.4406,
            "lng": 78.3506,
            "event_time": "2026-12-10T15:10:00Z",
            "private_details": {
                "inner_zip_item": "anodized sleeve",
                "sticker": "RUSTCONF",
                "keychain": "serial 9942",
            },
        },
    )
    assert found_resp.status_code == 201

    # 2. Owner logs matching lost laptop and gets immediate match + duplicate warning on second submit
    lost_payload = {
        "type": "lost",
        "category": "laptop",
        "colour": "space grey",
        "brand": "Apple",
        "ocr_text": "MACBOOK M3",
        "distinctive_features": ["carbon skin", "corner dent"],
        "description": "Lost space grey Apple MacBook near Student Center.",
        "image_url": "/demo/lost-backpack.svg",
        "zone": "Student Center",
        "lat": 17.4405,
        "lng": 78.3505,
        "event_time": "2026-12-10T14:50:00Z",
        "private_details": {
            "inner_zip_item": "anodized sleeve",
            "sticker": "RUSTCONF",
            "keychain": "serial 9942",
        },
    }
    lost_resp = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {owner_token}"},
        json=lost_payload,
    )
    assert lost_resp.status_code == 201
    matches = lost_resp.json()["matches"]
    assert len(matches) >= 1
    match_id = matches[0]["id"]

    # Duplicate check triggers on immediate repeat
    dup_resp = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {owner_token}"},
        json=lost_payload,
    )
    assert dup_resp.status_code == 201
    assert dup_resp.json()["duplicate_warning"] is not None

    # 3. Verification quiz passes (2/3)
    verify_resp = client.post(
        f"/api/verification/{match_id}/submit",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "answers": [
                {"index": 0, "answer": "anodized sleeve"},
                {"index": 1, "answer": "RUSTCONF"},
                {"index": 2, "answer": "wrong guess"},
            ]
        },
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["passed"] is True
    qr_token = verify_resp.json()["handover_token"]
    assert qr_token

    # 4. QR PNG endpoint returns valid PNG
    png_resp = client.get(f"/api/handover/{qr_token}/qr.png")
    assert png_resp.status_code == 200
    assert png_resp.content.startswith(b"\x89PNG")

    # 5. Admin scans token -> Returned
    scan_resp = client.post(
        "/api/admin/scan",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"token": qr_token},
    )
    assert scan_resp.status_code == 200
    assert scan_resp.json()["status"] == "returned"

    # 6. Admin resets demo cleanly
    reset_resp = client.post(
        "/api/admin/reset-demo",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert reset_resp.status_code == 200
    assert reset_resp.json()["reset"] is True


def test_real_user_registration_custom_item_claim_and_delete():
    # Register two real users with passwords
    reg_finder = client.post(
        "/api/auth/register",
        json={"name": "Riya Finder", "email": "riya@realapp.test", "password": "secretpassword123"},
    )
    assert reg_finder.status_code == 201
    finder_jwt = reg_finder.json()["access_token"]

    # Duplicate email rejected
    dup_reg = client.post(
        "/api/auth/register",
        json={"name": "Riya", "email": "riya@realapp.test", "password": "secretpassword123"},
    )
    assert dup_reg.status_code == 409

    # Wrong password rejected, valid password succeeds
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "riya@realapp.test", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    ok_login = client.post(
        "/api/auth/login",
        json={"email": "riya@realapp.test", "password": "secretpassword123"},
    )
    assert ok_login.status_code == 200

    reg_owner = client.post(
        "/api/auth/register",
        json={"name": "Karan Owner", "email": "karan@realapp.test", "password": "ownerpassword99"},
    )
    assert reg_owner.status_code == 201
    owner_jwt = reg_owner.json()["access_token"]

    # Finder submits a completely custom item at a custom location with custom private clues
    found_resp = client.post(
        "/api/reports",
        headers={"Authorization": f"Bearer {finder_jwt}"},
        json={
            "type": "found",
            "category": "headphones",
            "colour": "black",
            "brand": "Sony",
            "ocr_text": "WH1000XM5",
            "distinctive_features": ["scuffed left earcup"],
            "description": "Found black Sony wireless headset near Metro Gate 2.",
            "image_url": None,
            "zone": "Metro Gate 2",
            "lat": 17.445,
            "lng": 78.355,
            "event_time": "2026-12-10T12:00:00Z",
            "private_details": {
                "bluetooth_device_name": "Karan XM5",
                "pouch_item": "airplane adapter",
                "serial_suffix": "4491",
            },
        },
    )
    assert found_resp.status_code == 201
    found_id = found_resp.json()["report"]["id"]
    assert found_resp.json()["report"]["image_url"] is None

    # Owner initiates direct claim from Public Board on that found item
    claim_resp = client.post(
        f"/api/matches/claim/{found_id}",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert claim_resp.status_code == 200
    match_id = claim_resp.json()["id"]

    # Owner takes custom dynamic quiz generated from Finder's custom clues
    quiz_resp = client.get(
        f"/api/verification/{match_id}",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert quiz_resp.status_code == 200
    assert len(quiz_resp.json()["questions"]) == 3

    submit_resp = client.post(
        f"/api/verification/{match_id}/submit",
        headers={"Authorization": f"Bearer {owner_jwt}"},
        json={
            "answers": [
                {"index": 0, "answer": "Karan XM5"},
                {"index": 1, "answer": "airplane adapter"},
                {"index": 2, "answer": "0000"},
            ]
        },
    )
    assert submit_resp.status_code == 200
    assert submit_resp.json()["passed"] is True
    assert submit_resp.json()["handover_token"]

    # Finder can delete their own report (other user forbidden)
    forbid_del = client.delete(
        f"/api/reports/{found_id}",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert forbid_del.status_code == 403

    ok_del = client.delete(
        f"/api/reports/{found_id}",
        headers={"Authorization": f"Bearer {finder_jwt}"},
    )
    assert ok_del.status_code == 200

    # Admin can clear demo items for a fresh clean workspace
    admin_jwt = _login("admin@khojai.demo")
    clear_resp = client.post(
        "/api/admin/clear-demo",
        headers={"Authorization": f"Bearer {admin_jwt}"},
    )
    assert clear_resp.status_code == 200
    assert client.get("/api/reports/public").json() == []


def test_edit_report_pickup_notes_security_headers_and_prod_guard(monkeypatch):
    from app.config import settings

    owner_jwt = _login("owner@khojai.demo")

    # Edit existing seeded report
    patch_resp = client.patch(
        "/api/reports/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        headers={"Authorization": f"Bearer {owner_jwt}"},
        json={"description": "Updated description with zipper patch", "zone": "Student Center"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["zone"] == "Student Center"
    assert patch_resp.headers.get("x-content-type-options") == "nosniff"
    assert patch_resp.headers.get("x-frame-options") == "DENY"

    # Pickup coordination notes on match (owner & finder ok, unrelated user forbidden)
    match_id = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
    note_resp = client.post(
        f"/api/matches/{match_id}/notes",
        headers={"Authorization": f"Bearer {owner_jwt}"},
        json={"message": "I can pick it up today at 5:30 PM."},
    )
    assert note_resp.status_code == 201
    assert note_resp.json()["author_role"] == "Owner"

    other_reg = client.post(
        "/api/auth/register",
        json={"name": "Random User", "email": "random@test.local", "password": "password123"},
    )
    other_jwt = other_reg.json()["access_token"]
    forbid_notes = client.get(
        f"/api/matches/{match_id}/notes",
        headers={"Authorization": f"Bearer {other_jwt}"},
    )
    assert forbid_notes.status_code == 403

    # Demo login must be blocked in production
    monkeypatch.setattr(settings, "APP_ENV", "production")
    prod_demo = client.post("/api/auth/demo-login", json={"email": "admin@khojai.demo"})
    assert prod_demo.status_code == 403
