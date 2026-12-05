from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.debugging_service import debugging_service
from app.services.storage import storage_service
from tests.conftest import make_auth_headers

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    storage_service.reset()
    debugging_service.reset()
    yield
    storage_service.reset()
    debugging_service.reset()


def test_investigate_error_modes():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "DebugApp"}, headers=headers).json()["id"]

    mock_res = {
        "content": "Division by zero occurs when denominator is 0.",
        "model": "openai/gpt-oss-120b",
        "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
    }
    with patch(
        "app.services.debugging_service.groq_client.chat_completion",
        new=AsyncMock(return_value=mock_res),
    ):
        res = client.post(
            "/api/v1/debugging/investigate",
            json={
                "project_id": pid,
                "error_message": "ZeroDivisionError: division by zero",
                "file_path": "main.py",
                "line": 5,
                "mode": "beginner",
            },
            headers=headers,
        )
    assert res.status_code == 200
    assert res.json()["mode"] == "beginner"
    assert "Division by zero" in res.json()["root_cause"]


def test_patch_security_approval_apply_and_rollback():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "PatchApp"}, headers=headers).json()["id"]
    f1 = client.post(
        f"/api/projects/{pid}/files",
        json={"name": "main.py", "is_folder": False, "content": "x = 1\n"},
        headers=headers,
    ).json()

    # Protected .env rejected
    env_patch = {
        "patch_id": "p-env",
        "project_id": pid,
        "explanation": "leak",
        "risk_level": "high",
        "files": [
            {
                "file_path": ".env",
                "original_content": "",
                "replacement_content": "KEY=1",
            }
        ],
    }
    assert (
        client.post("/api/v1/debugging/patches/validate", json=env_patch, headers=headers).status_code
        == 403
    )

    # Valid patch requires explicit_approval=True
    valid_patch = {
        "patch_id": "p-1",
        "project_id": pid,
        "explanation": "Update x to 2",
        "risk_level": "low",
        "files": [
            {
                "file_path": "main.py",
                "original_content": "x = 1\n",
                "replacement_content": "x = 2\n",
            }
        ],
    }
    assert (
        client.post(
            "/api/v1/debugging/patches/apply",
            json={"patch": valid_patch, "approved_files": ["main.py"], "explicit_approval": False},
            headers=headers,
        ).status_code
        == 400
    )

    # Apply with explicit approval
    applied = client.post(
        "/api/v1/debugging/patches/apply",
        json={"patch": valid_patch, "approved_files": ["main.py"], "explicit_approval": True},
        headers=headers,
    )
    assert applied.status_code == 200
    change_id = applied.json()["change_id"]
    assert client.get(f"/api/projects/{pid}/files/{f1['id']}", headers=headers).json()["content"] == "x = 2\n"

    # Stale patch rejected (409)
    assert (
        client.post("/api/v1/debugging/patches/validate", json=valid_patch, headers=headers).status_code
        == 409
    )

    # Rollback succeeds
    rb = client.post(f"/api/v1/debugging/history/{change_id}/rollback", headers=headers)
    assert rb.status_code == 200
    assert rb.json()["status"] == "rolled_back"
    assert client.get(f"/api/projects/{pid}/files/{f1['id']}", headers=headers).json()["content"] == "x = 1\n"
