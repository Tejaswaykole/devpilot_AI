from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
import pytest

from app.code_score.scoring_engine import code_score_engine
from app.main import app
from app.services.storage import storage_service
from tests.conftest import make_auth_headers

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset():
    storage_service.reset()
    code_score_engine.reset()
    yield
    storage_service.reset()
    code_score_engine.reset()


def test_static_code_score_deterministic_and_no_ai():
    headers_a = make_auth_headers("user-a")
    headers_b = make_auth_headers("user-b")
    pid = client.post("/api/projects", json={"name": "ScoreProj"}, headers=headers_a).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        json={"name": "main.py", "is_folder": False, "content": "eval('1+1')\n"},
        headers=headers_a,
    )

    with patch("app.code_score.scoring_engine.groq_client.chat_completion") as mock_groq:
        r1 = client.post(
            "/api/v1/code-score/evaluate",
            json={"project_id": pid, "mode": "static"},
            headers=headers_a,
        )
        r2 = client.post(
            "/api/v1/code-score/evaluate",
            json={"project_id": pid, "mode": "static"},
            headers=headers_a,
        )
        assert mock_groq.call_count == 0

    assert r1.status_code == 200
    assert r1.json()["overall_score"] == r2.json()["overall_score"]
    dims = {d["id"]: d for d in r1.json()["dimensions"]}
    assert dims["accessibility"]["status"] == "not_applicable"
    assert dims["google_services"]["status"] == "not_applicable"
    assert dims["problem_alignment"]["status"] == "unavailable"
    assert any(f["rule_id"] == "SEC_DYNAMIC_EXEC" for f in r1.json()["findings"])

    # History isolation
    assert len(client.get(f"/api/v1/code-score/history/{pid}", headers=headers_a).json()) == 2
    assert len(client.get(f"/api/v1/code-score/history/{pid}", headers=headers_b).json()) == 0


def test_ai_assisted_code_score():
    headers = make_auth_headers("user-1")
    pid = client.post("/api/projects", json={"name": "AiScoreProj"}, headers=headers).json()["id"]
    client.post(
        f"/api/projects/{pid}/files",
        json={"name": "app.py", "is_folder": False, "content": "print('ok')\n"},
        headers=headers,
    )
    mock_res = {
        "content": '{"overall_score": 88, "findings": [{"rule_id": "AI_DOC", "dimension": "code_quality", "severity": "low", "file_path": "app.py", "line": 1, "message": "Add module docstring", "recommendation": "Add docstring", "confidence": "high"}]}',
        "model": "openai/gpt-oss-120b",
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
    }
    with patch(
        "app.code_score.scoring_engine.groq_client.chat_completion",
        new=AsyncMock(return_value=mock_res),
    ):
        res = client.post(
            "/api/v1/code-score/evaluate",
            json={"project_id": pid, "mode": "ai_assisted"},
            headers=headers,
        )
    assert res.status_code == 200
    body = res.json()
    evaluated = [d for d in body["dimensions"] if d["status"] == "evaluated"]
    expected = round((sum(d["score"] for d in evaluated) / sum(d["max_score"] for d in evaluated)) * 100.0, 1)
    assert body["overall_score"] == expected
    assert res.json()["mode"] == "ai_assisted"
