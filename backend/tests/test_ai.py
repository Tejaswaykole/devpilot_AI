from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services.ai_orchestrator import ai_orchestrator
from app.services.code_intelligence import analyze_source_file
from app.services.context_engine import is_excluded_path
from app.services.storage import storage_service
from tests.conftest import make_auth_headers

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_state():
    storage_service.reset()
    ai_orchestrator.reset()
    yield
    storage_service.reset()
    ai_orchestrator.reset()


def test_python_ast_symbol_and_syntax_analysis():
    code = (
        "import os\n"
        "from pathlib import Path\n\n"
        "class Worker:\n"
        "    def run(self):\n"
        "        return True\n\n"
        "async def fetch_data():\n"
        "    return 1\n"
    )
    analysis = analyze_source_file("app/worker.py", code)
    assert analysis.parser_supported is True
    assert analysis.language == "python"
    assert "os" in analysis.imports
    names = [(s.kind, s.name) for s in analysis.symbols]
    assert ("class", "Worker") in names
    assert ("method", "run") in names
    assert ("async_function", "fetch_data") in names
    assert analysis.syntax_issues == []

    bad = analyze_source_file("broken.py", "def oops(:\n  pass")
    assert len(bad.syntax_issues) == 1


def test_secret_and_noise_exclusion():
    assert is_excluded_path(".env") is True
    assert is_excluded_path("backend/.env.local") is True
    assert is_excluded_path(".env.example") is False
    assert is_excluded_path("node_modules/react/index.js") is True
    assert is_excluded_path("certs/server.key") is True
    assert is_excluded_path("src/main.py") is False


def test_project_summary_and_context_retrieval():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "DevPilot"}, headers=headers).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        json={"name": "main.py", "is_folder": False, "content": "def hello():\n    return 'world'\n"},
        headers=headers,
    )
    client.post(
        f"/api/projects/{pid}/files",
        json={"name": ".env", "is_folder": False, "content": "SECRET=123"},
        headers=headers,
    )

    summary = client.post(f"/api/v1/ai/project-summary?project_id={pid}", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["total_files"] == 1  # .env excluded

    ctx = client.post(
        "/api/v1/ai/context",
        json={"project_id": pid, "query": "hello function"},
        headers=headers,
    )
    assert ctx.status_code == 200
    refs = ctx.json()["referenced_files"]
    assert len(refs) == 1
    assert refs[0]["path"] == "main.py"
    assert "hello" in refs[0]["symbols"]


def test_ai_chat_with_mocked_groq_and_conversation_history():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "App"}, headers=headers).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        json={"name": "app.py", "is_folder": False, "content": "x = 42"},
        headers=headers,
    )

    mock_response = {
        "content": "Verified: `app.py` defines `x = 42`.",
        "model": "llama-3.3-70b-versatile",
        "usage": {"prompt_tokens": 50, "completion_tokens": 12, "total_tokens": 62},
    }

    with patch(
        "app.services.ai_orchestrator.groq_client.chat_completion",
        new=AsyncMock(return_value=mock_response),
    ):
        res = client.post(
            "/api/v1/ai/chat",
            json={"project_id": pid, "prompt": "What is in app.py?"},
            headers=headers,
        )
    assert res.status_code == 200
    data = res.json()
    conv_id = data["conversation_id"]
    assert data["message"]["total_tokens"] == 62

    convs = client.get(f"/api/v1/ai/conversations?project_id={pid}", headers=headers)
    assert convs.status_code == 200
    assert len(convs.json()) == 1

    detail = client.get(f"/api/v1/ai/conversations/{conv_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 2
