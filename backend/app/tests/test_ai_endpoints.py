from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_ai_status_and_admin_guard_on_configure():
    status_resp = client.get("/api/ai/status")
    assert status_resp.status_code == 200
    body = status_resp.json()
    assert "gemini_configured" in body
    assert "capabilities" in body

    # Unauthenticated configure rejected (401)
    anon_resp = client.post("/api/ai/configure", json={"api_key": "AIzaFakeKey123456"})
    assert anon_resp.status_code == 401

    # Non-admin configure rejected (403)
    user_token = _login("owner@khojai.demo")
    user_resp = client.post(
        "/api/ai/configure",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"api_key": "AIzaFakeKey123456"},
    )
    assert user_resp.status_code == 403


def test_detective_chat_and_semantic_search_redact_private_details():
    chat_resp = client.post(
        "/api/ai/chat",
        json={"message": "Did anyone find a navy backpack near Library?"},
    )
    assert chat_resp.status_code == 200
    reply = chat_resp.json()["reply"]
    assert "backpack" in reply.lower() or "match" in reply.lower()
    # Must never leak private hidden verification clues
    assert "usb drive" not in reply.lower()
    assert "hot wheels" not in reply.lower()

    search_resp = client.get("/api/ai/semantic-search?q=wildcraft+backpack")
    assert search_resp.status_code == 200
    results = search_resp.json()
    assert len(results) >= 1
    assert results[0]["report"]["category"] == "backpack"
    for item in results:
        assert "private_details" not in item["report"]


def test_suggest_private_clues():
    resp = client.post(
        "/api/ai/suggest-clues",
        json={"category": "earbuds", "description": "White wireless earbuds case"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "inner_zip_item" in data
    assert "tips" in data
