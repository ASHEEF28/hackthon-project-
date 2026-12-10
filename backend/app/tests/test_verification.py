from fastapi.testclient import TestClient

from app.agents.ownership_guardian import OwnershipGuardianAgent
from app.main import app

client = TestClient(app)


def _login(email: str) -> str:
    resp = client.post("/api/auth/demo-login", json={"email": email})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_ownership_guardian_pass_and_fail_thresholds():
    agent = OwnershipGuardianAgent()
    questions = [
        {"question": "What item was inside the inner zip?", "expected_answer": "USB drive"},
        {"question": "What sticker was on the bag?", "expected_answer": "CSE 2026"},
        {"question": "What keychain was attached?", "expected_answer": "red Hot Wheels car"},
    ]

    # 2 out of 3 correct should pass
    pass_result = agent.evaluate_answers(
        questions,
        [
            {"index": 0, "answer": "a usb drive"},
            {"index": 1, "answer": "CSE 2026"},
            {"index": 2, "answer": "blue ribbon"},
        ],
    )
    assert pass_result["passed"] is True
    assert pass_result["score"] == 2

    # 1 out of 3 correct should fail
    fail_result = agent.evaluate_answers(
        questions,
        [
            {"index": 0, "answer": "wallet"},
            {"index": 1, "answer": "CSE 2026"},
            {"index": 2, "answer": "green tag"},
        ],
    )
    assert fail_result["passed"] is False
    assert fail_result["score"] == 1


def test_verification_quiz_hides_answers_and_authorizes_owner():
    owner_token = _login("owner@khojai.demo")
    finder_token = _login("finder@khojai.demo")
    match_id = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"

    # Finder cannot take owner's verification quiz
    denied = client.get(
        f"/api/verification/{match_id}",
        headers={"Authorization": f"Bearer {finder_token}"},
    )
    assert denied.status_code == 403

    # Owner gets 3 questions without expected_answer leaked
    quiz_resp = client.get(
        f"/api/verification/{match_id}",
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert quiz_resp.status_code == 200
    data = quiz_resp.json()
    assert len(data["questions"]) == 3
    for q in data["questions"]:
        assert "expected_answer" not in q

    # Failing attempt returns passed=False and no token
    fail_resp = client.post(
        f"/api/verification/{match_id}/submit",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "answers": [
                {"index": 0, "answer": "umbrella"},
                {"index": 1, "answer": "wrong text"},
                {"index": 2, "answer": "silver star"},
            ]
        },
    )
    assert fail_resp.status_code == 200
    assert fail_resp.json()["passed"] is False
    assert fail_resp.json()["handover_token"] is None
