from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.storage import storage_service
from tests.conftest import make_auth_headers

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset():
    storage_service.reset()
    yield
    storage_service.reset()


def test_workspace_search_git_history_and_state():
    headers_a = make_auth_headers("user-a")
    headers_b = make_auth_headers("user-b")

    # Create project & file for User A
    pid = client.post("/api/projects", json={"name": "SearchProj"}, headers=headers_a).json()["id"]
    f = client.post(
        f"/api/projects/{pid}/files",
        json={"name": "app.py", "is_folder": False, "content": "def calculate_tax():\n    return 42\n"},
        headers=headers_a,
    ).json()

    # Search exact & regex
    s1 = client.post(
        "/api/v1/workspace/search",
        json={"project_id": pid, "query": "calculate_tax", "whole_word": True},
        headers=headers_a,
    )
    assert s1.status_code == 200
    assert s1.json()["total_matches"] == 1
    assert s1.json()["files"][0]["matches"][0]["line"] == 1

    # Invalid regex rejected
    bad_re = client.post(
        "/api/v1/workspace/search",
        json={"project_id": pid, "query": "[unclosed", "use_regex": True},
        headers=headers_a,
    )
    assert bad_re.status_code == 400

    # Git init, stage, commit, log
    assert client.post(f"/api/v1/workspace/git/init?project_id={pid}", headers=headers_a).status_code == 200
    assert client.post(
        "/api/v1/workspace/git/stage",
        json={"project_id": pid, "file_path": "app.py"},
        headers=headers_a,
    ).status_code == 200
    assert client.post(
        "/api/v1/workspace/git/commit",
        json={"project_id": pid, "message": "Initial commit"},
        headers=headers_a,
    ).status_code == 200
    log = client.get(f"/api/v1/workspace/git/log?project_id={pid}", headers=headers_a)
    assert log.status_code == 200
    assert log.json()[0]["message"] == "Initial commit"

    # Manual save records Project History & restore works
    client.put(
        f"/api/projects/{pid}/files/{f['id']}/content",
        json={"content": "def calculate_tax():\n    return 99\n", "version": 1},
        headers=headers_a,
    )
    hist = client.get(f"/api/v1/workspace/history/{pid}", headers=headers_a)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    hid = hist.json()[0]["id"]
    restored = client.post(f"/api/v1/workspace/history/{pid}/restore/{hid}", headers=headers_a)
    assert restored.status_code == 200
    assert "42" in restored.json()["content"]

    # Per-user Workspace State isolation
    client.put(
        "/api/v1/workspace/state",
        json={"last_project_id": pid, "open_tabs": [f["id"]], "active_file_id": f["id"]},
        headers=headers_a,
    )
    assert client.get("/api/v1/workspace/state", headers=headers_a).json()["last_project_id"] == pid
    assert client.get("/api/v1/workspace/state", headers=headers_b).json()["last_project_id"] is None
