import io
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.config import Settings, settings
from app.main import app
from app.services.gemini_service import GeminiService
from app.services.maps_service import MapsService

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_rate_limiter_enforces_429_on_burst():
    headers = {"X-Test-RateLimit": "1"}
    statuses = [
        client.post(
            "/api/auth/login",
            headers=headers,
            json={"email": "nobody@test.local", "password": "wrong"},
        ).status_code
        for _ in range(32)
    ]
    assert 429 in statuses


def test_admin_overview_notifications_handover_issue_and_storage_upload(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))
    owner_jwt = _login("owner@khojai.demo")
    admin_jwt = _login("admin@khojai.demo")

    # Upload actual PNG bytes through /api/vision/analyse
    fake_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    up_resp = client.post(
        "/api/vision/analyse",
        data={"description": "Matte black Hydro Flask bottle with carabiner clip"},
        files={"file": ("bottle.png", io.BytesIO(fake_png), "image/png")},
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["image_url"].startswith("/uploads/")

    # Notifications list and mark read
    notifs = client.get("/api/notifications", headers={"Authorization": f"Bearer {owner_jwt}"})
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1
    nid = notifs.json()[0]["id"]
    mark = client.post(f"/api/notifications/{nid}/read", headers={"Authorization": f"Bearer {owner_jwt}"})
    assert mark.status_code == 200
    assert mark.json()["read"] is True

    # Handover issue fails before verification, succeeds after verification
    match_id = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
    pre_issue = client.post(
        f"/api/handover/{match_id}/issue",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert pre_issue.status_code == 400

    client.post(
        f"/api/verification/{match_id}/submit",
        headers={"Authorization": f"Bearer {owner_jwt}"},
        json={
            "answers": [
                {"index": 0, "answer": "USB drive"},
                {"index": 1, "answer": "CSE 2026"},
                {"index": 2, "answer": "red Hot Wheels car"},
            ]
        },
    )
    issued = client.post(
        f"/api/handover/{match_id}/issue",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert issued.status_code == 200
    token = issued.json()["token"]

    status_resp = client.get(f"/api/handover/{token}")
    assert status_resp.status_code == 200
    assert status_resp.json()["valid"] is True

    # Enriched Admin overview includes item_title and zones
    overview = client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_jwt}"})
    assert overview.status_code == 200
    assert overview.json()["matches"][0]["item_title"]
    assert overview.json()["matches"][0]["lost_zone"] == "Cafeteria"

    # Matchmaker re-run endpoint
    rerun = client.post(
        "/api/matches/run/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        headers={"Authorization": f"Bearer {owner_jwt}"},
    )
    assert rerun.status_code == 200


def test_mocked_live_gemini_service_and_maps_plausibility(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    class FakeModels:
        def generate_content(self, model, contents, config=None):
            prompt = contents if isinstance(contents, str) else str(contents[0])
            if '"ok": true' in prompt:
                return SimpleNamespace(text='{"ok": true}')
            if "Extract structured item attributes" in prompt:
                return SimpleNamespace(
                    text='{"category":"wallet","colour":"brown","brand":"Fossil","ocr_text":null,"distinctive_features":["worn corner"],"confidence":0.93}'
                )
            if "Compare these two" in prompt:
                return SimpleNamespace(
                    text='{"visual_similarity": 0.94, "visual_notes": "Identical leather grain."}'
                )
            if "Explain in exactly 2 short sentences" in prompt:
                return SimpleNamespace(text="Both wallets match in leather tone. Timing is plausible.")
            if "Generate 3 ownership verification questions" in prompt:
                return SimpleNamespace(
                    text='[{"question":"Q1?","expected_answer":"A1"},{"question":"Q2?","expected_answer":"A2"},{"question":"Q3?","expected_answer":"A3"}]'
                )
            if "Ownership Guardian verifier" in prompt:
                return SimpleNamespace(text='{"match": true}')
            if "Suggest 3 specific" in prompt:
                return SimpleNamespace(
                    text='{"inner_zip_item":"metro card","sticker":"none","keychain":"brass ring","tips":["Check inside slot"]}'
                )
            return SimpleNamespace(text="Match found near Library 2F.")

        def embed_content(self, model, contents):
            items = contents if isinstance(contents, list) else [contents]
            return SimpleNamespace(embeddings=[SimpleNamespace(values=[0.5, 0.5, 0.7]) for _ in items])

    fake_client = SimpleNamespace(models=FakeModels())
    svc = GeminiService()
    monkeypatch.setattr(svc, "_get_client", lambda api_key_override=None: fake_client)

    assert svc.verify_connection()["connected"] is True
    extracted = svc.analyse_item_text("Brown Fossil leather wallet")
    assert extracted["category"] == "wallet"
    assert extracted["brand"] == "Fossil"
    assert svc.semantic_similarity("wallet", "leather wallet") > 0.9
    assert svc.evaluate_semantic_answer("Q?", "USB drive", "pendrive") is True
    assert svc.suggest_private_clues("wallet")["inner_zip_item"] == "metro card"
    assert svc.detective_chat("Any wallet?", [], [])["live"] is True
    assert len(svc.generate_verification_questions({"card": "ID"})) == 3

    # MapsService plausibility checks
    maps = MapsService()
    far_check = maps.analyze_movement(
        {"zone": "Unknown A", "lat": 17.44, "lng": 78.35, "event_time": "2026-12-10T10:00:00Z"},
        {"zone": "Unknown B", "lat": 17.49, "lng": 78.40, "event_time": "2026-12-10T10:20:00Z"},
    )
    assert far_check["plausibility"] == "Low"


def test_settings_accepts_lowercase_hex_jwt_and_qr_secrets():
    jwt_hex = "a" * 64
    qr_hex = "b" * 64
    cfg = Settings(JWT_SECRET=jwt_hex, QR_SECRET=qr_hex)
    assert cfg.effective_jwt_secret == jwt_hex
    assert cfg.effective_qr_secret == qr_hex


def test_settings_uses_temp_paths_on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    cfg = Settings()
    assert cfg.STORAGE_DIR != "uploads"
    assert cfg.SQLITE_DB_PATH != "khojai_demo.db"


