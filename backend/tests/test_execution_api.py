from fastapi.testclient import TestClient

from app.main import app
from app.services.error_parser import parse_runtime_errors
from tests.conftest import make_auth_headers

client = TestClient(app)


def test_list_runtimes():
    res = client.get("/api/v1/execution/runtimes")
    assert res.status_code == 200
    ids = [r["language_id"] for r in res.json()]
    assert "python" in ids
    assert "javascript" in ids
    assert "typescript" in ids
    assert "html" in ids


def test_execution_api_auth_and_unavailable_sandbox():
    # Unauthenticated rejected
    assert client.post("/api/v1/execution/run", json={"project_id": "p1", "file_path": "main.py"}).status_code == 401

    headers_a = make_auth_headers("user-a")
    pid = client.post("/api/projects", json={"name": "ExecProj"}, headers=headers_a).json()["id"]

    # Cross-user denied
    headers_b = make_auth_headers("user-b")
    assert (
        client.post(
            "/api/v1/execution/run",
            json={"project_id": pid, "file_path": "main.py"},
            headers=headers_b,
        ).status_code
        == 403
    )

    # Unavailable sandbox returns 503
    res = client.post(
        "/api/v1/execution/run",
        json={"project_id": pid, "file_path": "main.py"},
        headers=headers_a,
    )
    assert res.status_code == 503


def test_error_parser_python_and_node():
    py_tb = 'Traceback (most recent call last):\n  File "main.py", line 12, in <module>\nZeroDivisionError: division by zero'
    py_errs = parse_runtime_errors("s1", "python", py_tb, "main.py")
    assert len(py_errs) == 1
    assert py_errs[0].error_type == "ZeroDivisionError"
    assert py_errs[0].line == 12

    js_tb = "ReferenceError: x is not defined\n    at Object.<anonymous> (app.js:7:5)"
    js_errs = parse_runtime_errors("s2", "javascript", js_tb, "app.js")
    assert len(js_errs) == 1
    assert js_errs[0].file_path == "app.js"
    assert js_errs[0].line == 7
