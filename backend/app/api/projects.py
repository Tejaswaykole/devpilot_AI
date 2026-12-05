from fastapi import APIRouter, Depends, Query, status

from app.core.security import AuthenticatedUser, get_current_user
from app.models.schemas import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services.storage import storage_service

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    search: str = Query(default=""),
    sort_by: str = Query(default="updated_at", pattern="^(updated_at|name|created_at)$"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[ProjectResponse]:
    return storage_service.list_projects(
        owner_id=user.user_id,
        search=search,
        sort_by=sort_by,
        order=order,
        access_token=user.access_token,
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ProjectResponse:
    return storage_service.create_project(
        owner_id=user.user_id, payload=payload, access_token=user.access_token
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ProjectResponse:
    return storage_service.get_project(
        owner_id=user.user_id, project_id=project_id, access_token=user.access_token
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ProjectResponse:
    return storage_service.update_project(
        owner_id=user.user_id,
        project_id=project_id,
        payload=payload,
        access_token=user.access_token,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    storage_service.delete_project(
        owner_id=user.user_id, project_id=project_id, access_token=user.access_token
    )
