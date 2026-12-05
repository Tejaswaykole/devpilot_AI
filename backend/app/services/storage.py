from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Optional
import uuid
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import validate_relative_path
from app.models.schemas import (
    FileCreate,
    FileNodeResponse,
    FileRename,
    FileSaveContent,
    FileTreeNode,
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.supabase_rest import supabase_rest


def _now() -> datetime:
    return datetime.now(timezone.utc)


_DEMO_STORE_PATH = Path(__file__).resolve().parents[2] / ".demo_workspace_store.json"


class WorkspaceStorageService:
    """Workspace storage service with Supabase PostgREST + persistent local demo store."""

    def __init__(self) -> None:
        self._projects: dict[str, dict] = {}
        self._files: dict[str, dict] = {}
        self._load_local_store()

    def _load_local_store(self) -> None:
        if settings.app_env == "test" or not _DEMO_STORE_PATH.exists():
            return
        try:
            data = json.loads(_DEMO_STORE_PATH.read_text(encoding="utf-8"))
            self._projects = data.get("projects", {})
            self._files = data.get("files", {})
        except Exception:
            pass

    def _save_local_store(self) -> None:
        if settings.app_env == "test":
            return
        try:
            _DEMO_STORE_PATH.write_text(
                json.dumps({"projects": self._projects, "files": self._files}, default=str),
                encoding="utf-8",
            )
        except Exception:
            pass

    def reset(self) -> None:
        self._projects.clear()
        self._files.clear()

    def _use_supabase(self, access_token: str | None) -> bool:
        if settings.app_env == "test":
            return False
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated Supabase access token is required.",
            )
        if settings.demo_auth_enabled:
            import jwt as _jwt
            try:
                if _jwt.decode(access_token, options={"verify_signature": False}).get("iss") == "devpilot-demo":
                    return False
            except Exception:
                pass
        return True

    # ------------------------------------------------------------------
    # Projects
    # ------------------------------------------------------------------
    def list_projects(
        self,
        owner_id: str,
        search: str = "",
        sort_by: str = "updated_at",
        order: str = "desc",
        access_token: str | None = None,
    ) -> list[ProjectResponse]:
        if self._use_supabase(access_token):
            assert access_token is not None
            params: dict[str, str] = {
                "select": "*",
                "order": f"{sort_by}.{'asc' if order.lower() == 'asc' else 'desc'}",
            }
            if search.strip():
                q = search.strip()
                params["or"] = f"(name.ilike.*{q}*,description.ilike.*{q}*)"
            rows = supabase_rest.select("projects", access_token, params=params)
            return [ProjectResponse(**r) for r in rows]

        items = [p for p in self._projects.values() if p["owner_id"] == owner_id]
        if search.strip():
            q = search.strip().lower()
            items = [
                p
                for p in items
                if q in p["name"].lower() or q in p["description"].lower()
            ]

        reverse = order.lower() != "asc"
        if sort_by == "name":
            items.sort(key=lambda p: p["name"].lower(), reverse=reverse)
        elif sort_by == "created_at":
            items.sort(key=lambda p: p["created_at"], reverse=reverse)
        else:
            items.sort(key=lambda p: p["updated_at"], reverse=reverse)

        return [ProjectResponse(**p) for p in items]

    def create_project(
        self, owner_id: str, payload: ProjectCreate, access_token: str | None = None
    ) -> ProjectResponse:
        name = payload.name.strip()
        if not name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Project name cannot be empty.",
            )
        if self._use_supabase(access_token):
            assert access_token is not None
            row = supabase_rest.insert(
                "projects",
                access_token,
                {
                    "owner_id": owner_id,
                    "name": name,
                    "description": payload.description.strip(),
                },
            )
            return ProjectResponse(**row)

        now = _now()
        project = {
            "id": str(uuid.uuid4()),
            "owner_id": owner_id,
            "name": name,
            "description": payload.description.strip(),
            "created_at": now,
            "updated_at": now,
        }
        self._projects[project["id"]] = project
        self._save_local_store()
        return ProjectResponse(**project)

    def _get_owned_project(self, owner_id: str, project_id: str) -> dict:
        project = self._projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )
        if project["owner_id"] != owner_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this project.",
            )
        return project

    def get_project(
        self, owner_id: str, project_id: str, access_token: str | None = None
    ) -> ProjectResponse:
        if self._use_supabase(access_token):
            assert access_token is not None
            rows = supabase_rest.select(
                "projects", access_token, params={"id": f"eq.{project_id}", "select": "*"}
            )
            if not rows:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
            return ProjectResponse(**rows[0])
        return ProjectResponse(**self._get_owned_project(owner_id, project_id))

    def update_project(
        self,
        owner_id: str,
        project_id: str,
        payload: ProjectUpdate,
        access_token: str | None = None,
    ) -> ProjectResponse:
        if self._use_supabase(access_token):
            assert access_token is not None
            updates: dict = {}
            if payload.name is not None:
                name = payload.name.strip()
                if not name:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Project name cannot be empty.",
                    )
                updates["name"] = name
            if payload.description is not None:
                updates["description"] = payload.description.strip()
            rows = supabase_rest.update(
                "projects", access_token, params={"id": f"eq.{project_id}"}, payload=updates
            )
            if not rows:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
            return ProjectResponse(**rows[0])

        project = self._get_owned_project(owner_id, project_id)
        if payload.name is not None:
            name = payload.name.strip()
            if not name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Project name cannot be empty.",
                )
            project["name"] = name
        if payload.description is not None:
            project["description"] = payload.description.strip()
        project["updated_at"] = _now()
        return ProjectResponse(**project)

    def delete_project(
        self, owner_id: str, project_id: str, access_token: str | None = None
    ) -> None:
        if self._use_supabase(access_token):
            assert access_token is not None
            self.get_project(owner_id, project_id, access_token=access_token)
            supabase_rest.delete("projects", access_token, params={"id": f"eq.{project_id}"})
            return

        self._get_owned_project(owner_id, project_id)
        del self._projects[project_id]
        to_delete = [
            fid for fid, f in self._files.items() if f["project_id"] == project_id
        ]
        for fid in to_delete:
            del self._files[fid]

    # ------------------------------------------------------------------
    # Files & Folders
    # ------------------------------------------------------------------
    def _get_owned_file(
        self, owner_id: str, project_id: str, file_id: str
    ) -> dict:
        self._get_owned_project(owner_id, project_id)
        node = self._files.get(file_id)
        if not node or node["project_id"] != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File or folder not found.",
            )
        return node

    def _ensure_unique_path(
        self, project_id: str, path: str, exclude_id: Optional[str] = None
    ) -> None:
        for fid, f in self._files.items():
            if (
                f["project_id"] == project_id
                and f["path"].lower() == path.lower()
                and fid != exclude_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A file or folder already exists at '{path}'.",
                )

    def get_project_tree(
        self, owner_id: str, project_id: str, access_token: str | None = None
    ) -> list[FileTreeNode]:
        if self._use_supabase(access_token):
            assert access_token is not None
            self.get_project(owner_id, project_id, access_token=access_token)
            project_files = supabase_rest.select(
                "files", access_token, params={"project_id": f"eq.{project_id}", "select": "*"}
            )
        else:
            self._get_owned_project(owner_id, project_id)
            project_files = [
                f for f in self._files.values() if f["project_id"] == project_id
            ]
        nodes: dict[str, FileTreeNode] = {}
        for f in project_files:
            nodes[f["id"]] = FileTreeNode(
                id=f["id"],
                project_id=f["project_id"],
                parent_id=f["parent_id"],
                name=f["name"],
                path=f["path"],
                is_folder=f["is_folder"],
                language=f["language"],
                version=f["version"],
                updated_at=f["updated_at"],
                children=[],
            )

        roots: list[FileTreeNode] = []
        for node in nodes.values():
            if node.parent_id and node.parent_id in nodes:
                nodes[node.parent_id].children.append(node)
            else:
                roots.append(node)

        def _sort_children(items: list[FileTreeNode]) -> None:
            items.sort(key=lambda n: (not n.is_folder, n.name.lower()))
            for item in items:
                if item.children:
                    _sort_children(item.children)

        _sort_children(roots)
        return roots

    def create_file(
        self,
        owner_id: str,
        project_id: str,
        payload: FileCreate,
        access_token: str | None = None,
    ) -> FileNodeResponse:
        clean_name = validate_relative_path(payload.name)
        if "/" in clean_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File or folder name cannot contain '/'. Use parent_id for nesting.",
            )
        if self._use_supabase(access_token):
            assert access_token is not None
            self.get_project(owner_id, project_id, access_token=access_token)
            parent_path = ""
            if payload.parent_id:
                parents = supabase_rest.select(
                    "files",
                    access_token,
                    params={"id": f"eq.{payload.parent_id}", "project_id": f"eq.{project_id}", "select": "*"},
                )
                if not parents:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent folder not found.")
                if not parents[0]["is_folder"]:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Parent must be a folder.")
                parent_path = parents[0]["path"]
            full_path = validate_relative_path(f"{parent_path}/{clean_name}" if parent_path else clean_name)
            row = supabase_rest.insert(
                "files",
                access_token,
                {
                    "project_id": project_id,
                    "parent_id": payload.parent_id,
                    "name": clean_name,
                    "path": full_path,
                    "is_folder": payload.is_folder,
                    "language": None if payload.is_folder else payload.language,
                    "content": "" if payload.is_folder else payload.content,
                    "version": 1,
                },
            )
            return FileNodeResponse(**row)

        project = self._get_owned_project(owner_id, project_id)

        parent_path = ""
        if payload.parent_id:
            parent = self._get_owned_file(owner_id, project_id, payload.parent_id)
            if not parent["is_folder"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Parent must be a folder.",
                )
            parent_path = parent["path"]

        full_path = f"{parent_path}/{clean_name}" if parent_path else clean_name
        full_path = validate_relative_path(full_path)
        self._ensure_unique_path(project_id, full_path)

        now = _now()
        node = {
            "id": str(uuid.uuid4()),
            "project_id": project_id,
            "parent_id": payload.parent_id,
            "name": clean_name,
            "path": full_path,
            "is_folder": payload.is_folder,
            "language": None if payload.is_folder else payload.language,
            "content": "" if payload.is_folder else payload.content,
            "version": 1,
            "created_at": now,
            "updated_at": now,
        }
        self._files[node["id"]] = node
        project["updated_at"] = now
        self._save_local_store()
        return FileNodeResponse(**node)

    def get_file(
        self,
        owner_id: str,
        project_id: str,
        file_id: str,
        access_token: str | None = None,
    ) -> FileNodeResponse:
        if self._use_supabase(access_token):
            assert access_token is not None
            rows = supabase_rest.select(
                "files",
                access_token,
                params={"id": f"eq.{file_id}", "project_id": f"eq.{project_id}", "select": "*"},
            )
            if not rows:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File or folder not found.")
            return FileNodeResponse(**rows[0])
        node = self._get_owned_file(owner_id, project_id, file_id)
        return FileNodeResponse(**node)

    def rename_file(
        self, owner_id: str, project_id: str, file_id: str, payload: FileRename
    ) -> FileNodeResponse:
        project = self._get_owned_project(owner_id, project_id)
        node = self._get_owned_file(owner_id, project_id, file_id)

        clean_name = validate_relative_path(payload.name)
        if "/" in clean_name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Name cannot contain '/'.",
            )

        old_path = node["path"]
        parent_prefix = old_path.rsplit("/", 1)[0] if "/" in old_path else ""
        new_path = f"{parent_prefix}/{clean_name}" if parent_prefix else clean_name
        new_path = validate_relative_path(new_path)

        self._ensure_unique_path(project_id, new_path, exclude_id=file_id)

        now = _now()
        node["name"] = clean_name
        node["path"] = new_path
        node["updated_at"] = now

        if node["is_folder"]:
            old_prefix = f"{old_path}/"
            new_prefix = f"{new_path}/"
            for f in self._files.values():
                if f["project_id"] == project_id and f["path"].startswith(old_prefix):
                    f["path"] = new_prefix + f["path"][len(old_prefix) :]
                    f["updated_at"] = now

        project["updated_at"] = now
        return FileNodeResponse(**node)

    def save_file_content(
        self,
        owner_id: str,
        project_id: str,
        file_id: str,
        payload: FileSaveContent,
        access_token: str | None = None,
    ) -> FileNodeResponse:
        if self._use_supabase(access_token):
            assert access_token is not None
            existing = self.get_file(owner_id, project_id, file_id, access_token=access_token)
            if existing.is_folder:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot save content to a folder.")
            if payload.version != existing.version:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="File was modified concurrently. Reload before saving.",
                )
            rows = supabase_rest.update(
                "files",
                access_token,
                params={"id": f"eq.{file_id}", "version": f"eq.{payload.version}"},
                payload={"content": payload.content, "version": payload.version + 1},
            )
            if not rows:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="File was modified concurrently. Reload before saving.",
                )
            return FileNodeResponse(**rows[0])

        project = self._get_owned_project(owner_id, project_id)
        node = self._get_owned_file(owner_id, project_id, file_id)

        if node["is_folder"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot save content to a folder.",
            )

        if payload.version != node["version"]:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="File was modified concurrently. Reload before saving.",
            )

        now = _now()
        node["content"] = payload.content
        node["version"] += 1
        node["updated_at"] = now
        project["updated_at"] = now
        self._save_local_store()
        return FileNodeResponse(**node)

    def delete_file(
        self,
        owner_id: str,
        project_id: str,
        file_id: str,
        access_token: str | None = None,
    ) -> None:
        if self._use_supabase(access_token):
            assert access_token is not None
            self.get_file(owner_id, project_id, file_id, access_token=access_token)
            supabase_rest.delete(
                "files", access_token, params={"id": f"eq.{file_id}", "project_id": f"eq.{project_id}"}
            )
            return

        project = self._get_owned_project(owner_id, project_id)
        node = self._get_owned_file(owner_id, project_id, file_id)

        to_delete = [file_id]
        if node["is_folder"]:
            prefix = f"{node['path']}/"
            to_delete.extend(
                fid
                for fid, f in self._files.items()
                if f["project_id"] == project_id and f["path"].startswith(prefix)
            )

        for fid in to_delete:
            if fid in self._files:
                del self._files[fid]
        project["updated_at"] = _now()


storage_service = WorkspaceStorageService()
