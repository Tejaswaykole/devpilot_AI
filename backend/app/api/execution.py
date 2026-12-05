import json
from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from app.core.security import AuthenticatedUser, get_current_user
from app.models.execution import (
    ExecutionOutput,
    ExecutionRequest,
    ExecutionSession,
    RuntimeDefinition,
    RuntimeErrorEvent,
)
from app.services.execution_manager import execution_manager
from app.services.runtime_registry import runtime_registry
from app.services.storage import storage_service

router = APIRouter(prefix="/api/v1/execution", tags=["execution"])


@router.get("/runtimes", response_model=list[RuntimeDefinition])
def list_runtimes() -> list[RuntimeDefinition]:
    return runtime_registry.list_runtimes()


@router.post("/run", response_model=ExecutionSession, status_code=status.HTTP_202_ACCEPTED)
async def start_execution(
    payload: ExecutionRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ExecutionSession:
    # Verify project ownership and collect project files for sandboxed execution
    storage_service.get_project(
        owner_id=user.user_id, project_id=payload.project_id, access_token=user.access_token
    )
    tree = storage_service.get_project_tree(
        owner_id=user.user_id, project_id=payload.project_id, access_token=user.access_token
    )
    files: dict[str, str] = {}

    def _collect(nodes: list) -> None:
        for n in nodes:
            if not n.is_folder:
                f = storage_service.get_file(
                    owner_id=user.user_id,
                    project_id=payload.project_id,
                    file_id=n.id,
                    access_token=user.access_token,
                )
                files[f.path] = f.content
            if n.children:
                _collect(n.children)

    _collect(tree)
    return await execution_manager.create_and_start_session(user.user_id, payload, files=files)


@router.get("/sessions", response_model=list[ExecutionSession])
def list_sessions(
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[ExecutionSession]:
    return [
        s for s in execution_manager._sessions.values() if s.user_id == user.user_id
    ]


@router.get("/{session_id}", response_model=ExecutionSession)
def get_session(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ExecutionSession:
    return execution_manager.get_session(user.user_id, session_id)


@router.get("/{session_id}/stream")
async def stream_execution_output(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
):
    outputs = execution_manager.get_outputs(user.user_id, session_id)

    async def _sse():
        for out in outputs:
            yield f"data: {json.dumps(out.model_dump(mode='json'))}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(_sse(), media_type="text/event-stream")


@router.post("/{session_id}/stop", response_model=ExecutionSession)
async def stop_execution(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ExecutionSession:
    return await execution_manager.stop_session(user.user_id, session_id)


@router.get("/{session_id}/errors", response_model=list[RuntimeErrorEvent])
def get_session_errors(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[RuntimeErrorEvent]:
    execution_manager.get_session(user.user_id, session_id)
    return []
