from fastapi import APIRouter, Depends, status

from app.api.workspace import record_project_history
from app.core.security import AuthenticatedUser, get_current_user
from app.models.schemas import (
    FileCreate,
    FileNodeResponse,
    FileRename,
    FileSaveContent,
    FileTreeNode,
)
from app.services.storage import storage_service

router = APIRouter(prefix="/api/projects/{project_id}", tags=["files"])


@router.get("/tree", response_model=list[FileTreeNode])
def get_project_tree(
    project_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[FileTreeNode]:
    return storage_service.get_project_tree(
        owner_id=user.user_id, project_id=project_id, access_token=user.access_token
    )


@router.post(
    "/files", response_model=FileNodeResponse, status_code=status.HTTP_201_CREATED
)
def create_file(
    project_id: str,
    payload: FileCreate,
    user: AuthenticatedUser = Depends(get_current_user),
) -> FileNodeResponse:
    return storage_service.create_file(
        owner_id=user.user_id,
        project_id=project_id,
        payload=payload,
        access_token=user.access_token,
    )


@router.get("/files/{file_id}", response_model=FileNodeResponse)
def get_file(
    project_id: str,
    file_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> FileNodeResponse:
    return storage_service.get_file(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=file_id,
        access_token=user.access_token,
    )


@router.patch("/files/{file_id}/rename", response_model=FileNodeResponse)
def rename_file(
    project_id: str,
    file_id: str,
    payload: FileRename,
    user: AuthenticatedUser = Depends(get_current_user),
) -> FileNodeResponse:
    return storage_service.rename_file(
        owner_id=user.user_id, project_id=project_id, file_id=file_id, payload=payload
    )


@router.put("/files/{file_id}/content", response_model=FileNodeResponse)
def save_file_content(
    project_id: str,
    file_id: str,
    payload: FileSaveContent,
    user: AuthenticatedUser = Depends(get_current_user),
) -> FileNodeResponse:
    prev = storage_service.get_file(
        owner_id=user.user_id, project_id=project_id, file_id=file_id, access_token=user.access_token
    )
    updated = storage_service.save_file_content(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=file_id,
        payload=payload,
        access_token=user.access_token,
    )
    record_project_history(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=updated.id,
        file_path=updated.path,
        version=updated.version,
        change_type="modify",
        change_source="manual",
        previous_content=prev.content,
        new_content=updated.content,
    )
    return updated


@router.delete("/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    project_id: str,
    file_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    storage_service.delete_file(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=file_id,
        access_token=user.access_token,
    )
