from fastapi import HTTPException
import pytest

from app.core.config import settings
from app.models.execution import ExecutionRequest, ExecutionSession, ExecutionStatus, RuntimeDefinition
from app.services.execution_manager import BaseExecutionRunner, ExecutionManager
from app.services.runtime_registry import runtime_registry


class FakeSafeRunner(BaseExecutionRunner):
    def is_available(self) -> bool:
        return True

    async def start(self, session: ExecutionSession, runtime: RuntimeDefinition) -> None:
        return None

    async def stop(self, session_id: str) -> None:
        return None


def test_runtime_registry_lookup_and_validation():
    py = runtime_registry.resolve("src/main.py")
    assert py.language_id == "python"
    assert runtime_registry.resolve("app.ts").language_id == "typescript"
    assert runtime_registry.resolve("index.html").language_id == "html"

    with pytest.raises(HTTPException) as exc:
        runtime_registry.get_by_language("ruby")
    assert exc.value.status_code == 400

    with pytest.raises(HTTPException) as exc2:
        runtime_registry.resolve("main.js", language_id="python")
    assert exc2.value.status_code == 400


@pytest.mark.anyio
async def test_execution_unavailable_by_default():
    mgr = ExecutionManager()
    with pytest.raises(HTTPException) as exc:
        await mgr.create_and_start_session(
            "user-1", ExecutionRequest(project_id="p1", file_path="main.py")
        )
    assert exc.value.status_code == 503


@pytest.mark.anyio
async def test_session_lifecycle_timeout_clamping_and_ownership():
    prev = settings.execution_enabled
    settings.execution_enabled = True
    try:
        mgr = ExecutionManager(runner=FakeSafeRunner())
        session = await mgr.create_and_start_session(
            "user-a",
            ExecutionRequest(project_id="p1", file_path="main.py", timeout=200),
        )
        assert session.status == ExecutionStatus.RUNNING
        assert session.timeout_seconds == settings.execution_max_timeout_seconds

        # Cross-user access denied
        with pytest.raises(HTTPException) as exc:
            mgr.get_session("user-b", session.session_id)
        assert exc.value.status_code == 403

        stopped = await mgr.stop_session("user-a", session.session_id)
        assert stopped.status == ExecutionStatus.STOPPED
    finally:
        settings.execution_enabled = prev


@pytest.mark.anyio
async def test_path_traversal_rejected():
    mgr = ExecutionManager(runner=FakeSafeRunner())
    with pytest.raises(HTTPException) as exc:
        await mgr.create_and_start_session(
            "user-1", ExecutionRequest(project_id="p1", file_path="../secret.py")
        )
    assert exc.value.status_code == 400
