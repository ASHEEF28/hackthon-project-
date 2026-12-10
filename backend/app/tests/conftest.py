import os

import pytest

from app.config import settings
from app.database import db


@pytest.fixture(autouse=True)
def isolated_test_environment(monkeypatch: pytest.MonkeyPatch):
    """Isolate unit tests from live external APIs unless RUN_LIVE_GEMINI_TESTS=1, and reset SQLite DB."""
    if os.environ.get("RUN_LIVE_GEMINI_TESTS") != "1":
        monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
        monkeypatch.setattr(settings, "GOOGLE_MAPS_API_KEY", "")
    db.reset()
    yield
    db.reset()


@pytest.fixture
def test_user_jwt():
    """Create a test user and return JWT token (registered during test session)."""
    import uuid
    from datetime import datetime, timezone

    # Create a test user directly in the database
    test_user_id = str(uuid.uuid4())
    db.upsert_profile({
        "id": test_user_id,
        "name": "Test User",
        "email": "testuser@example.com",
        "role": "user",
    })
    
    # Generate JWT token
    from app.security import create_access_token
    token = create_access_token(
        user_id=test_user_id,
        email="testuser@example.com",
        name="Test User",
        role="user",
    )
    return token


@pytest.fixture
def test_admin_jwt():
    """Create a test admin user and return JWT token."""
    import uuid

    # Create a test admin user
    test_user_id = str(uuid.uuid4())
    db.upsert_profile({
        "id": test_user_id,
        "name": "Admin User",
        "email": "admin@example.com",
        "role": "admin",
    })
    
    # Generate JWT token
    from app.security import create_access_token
    token = create_access_token(
        user_id=test_user_id,
        email="admin@example.com",
        name="Admin User",
        role="admin",
    )
    return token


@pytest.fixture
def sample_lost_report():
    """Provide a sample lost report for tests."""
    from datetime import datetime, timezone
    return {
        "category": "backpack",
        "colour": "navy blue",
        "brand": "Wildcraft",
        "ocr_text": "CSE 2026",
        "description": "Navy Wildcraft backpack with red keychain",
        "distinctive_features": ["red keychain", "torn left strap"],
        "image_url": "lost.jpg",
        "lat": 17.4400,
        "lng": 78.3500,
        "event_time": datetime(2026, 12, 10, 13, 30, tzinfo=timezone.utc),
    }


@pytest.fixture
def sample_found_report():
    """Provide a sample found report for tests."""
    from datetime import datetime, timezone
    return {
        "category": "backpack",
        "colour": "navy blue",
        "brand": "Wildcraft",
        "ocr_text": "CSE 2026",
        "description": "Found navy bag with red keychain near library",
        "distinctive_features": ["red keychain", "torn left strap"],
        "image_url": "found.jpg",
        "lat": 17.4420,
        "lng": 78.3520,
        "event_time": datetime(2026, 12, 10, 14, 10, tzinfo=timezone.utc),
    }