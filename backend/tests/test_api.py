from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.storage import storage_service
from tests.conftest import make_auth_headers

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_storage():
    storage_service.reset()
    yield
    storage_service.reset()


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.json()["version"] == "0.6.0"


def test_auth_required_and_expired_rejected():
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/projects", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/api/projects", headers=make_auth_headers(expired=True)).status_code == 401


def test_project_crud_and_search_sort():
    headers = make_auth_headers("user-1")
    p1 = client.post(
        "/api/projects", json={"name": "Alpha", "description": "Python app"}, headers=headers
    )
    assert p1.status_code == 201
    p1_id = p1.json()["id"]

    p2 = client.post(
        "/api/projects", json={"name": "Beta", "description": "Web frontend"}, headers=headers
    )
    assert p2.status_code == 201

    # Search
    res_search = client.get("/api/projects?search=alpha", headers=headers)
    assert res_search.status_code == 200
    assert len(res_search.json()) == 1
    assert res_search.json()[0]["name"] == "Alpha"

    # Sort by name asc
    res_sort = client.get("/api/projects?sort_by=name&order=asc", headers=headers)
    assert [p["name"] for p in res_sort.json()] == ["Alpha", "Beta"]

    # Rename
    res_upd = client.patch(f"/api/projects/{p1_id}", json={"name": "Alpha V2"}, headers=headers)
    assert res_upd.status_code == 200
    assert res_upd.json()["name"] == "Alpha V2"

    # Delete
    res_del = client.delete(f"/api/projects/{p1_id}", headers=headers)
    assert res_del.status_code == 204
    assert client.get(f"/api/projects/{p1_id}", headers=headers).status_code == 404


def test_project_ownership_isolation():
    res = client.post(
        "/api/projects",
        json={"name": "Private"},
        headers=make_auth_headers("user-a"),
    )
    pid = res.json()["id"]

    forbidden = client.get(
        f"/api/projects/{pid}", headers=make_auth_headers("user-b")
    )
    assert forbidden.status_code == 403


def test_file_folder_crud_and_concurrency():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "Workspace"}, headers=headers).json()["id"]

    # Create folder
    folder = client.post(
        f"/api/projects/{pid}/files",
        json={"name": "src", "is_folder": True},
        headers=headers,
    )
    assert folder.status_code == 201
    folder_id = folder.json()["id"]

    # Create file inside folder
    file_res = client.post(
        f"/api/projects/{pid}/files",
        json={
            "name": "main.py",
            "parent_id": folder_id,
            "is_folder": False,
            "language": "python",
            "content": "print('hello')",
        },
        headers=headers,
    )
    assert file_res.status_code == 201
    file_id = file_res.json()["id"]
    assert file_res.json()["path"] == "src/main.py"
    assert file_res.json()["version"] == 1

    # Duplicate name rejected
    dup = client.post(
        f"/api/projects/{pid}/files",
        json={"name": "main.py", "parent_id": folder_id, "is_folder": False},
        headers=headers,
    )
    assert dup.status_code == 409

    # Path traversal rejected
    trav = client.post(
        f"/api/projects/{pid}/files",
        json={"name": "../evil.py", "is_folder": False},
        headers=headers,
    )
    assert trav.status_code == 400

    # Save content with valid version
    save_ok = client.put(
        f"/api/projects/{pid}/files/{file_id}/content",
        json={"content": "print('updated')", "version": 1},
        headers=headers,
    )
    assert save_ok.status_code == 200
    assert save_ok.json()["version"] == 2

    # Stale version rejected
    save_stale = client.put(
        f"/api/projects/{pid}/files/{file_id}/content",
        json={"content": "stale", "version": 1},
        headers=headers,
    )
    assert save_stale.status_code == 409

    # Tree retrieval
    tree = client.get(f"/api/projects/{pid}/tree", headers=headers)
    assert tree.status_code == 200
    assert len(tree.json()) == 1
    assert tree.json()[0]["children"][0]["name"] == "main.py"
