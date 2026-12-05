from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.core.security import AuthenticatedUser, get_current_user, validate_relative_path
from app.models.schemas import FileSaveContent
from app.services.context_engine import is_excluded_path
from app.services.storage import storage_service

router = APIRouter(prefix="/api/v1/workspace", tags=["workspace"])

_WORKSPACE_STATES: dict[str, dict[str, Any]] = {}
_PROJECT_HISTORY: dict[str, list[dict[str, Any]]] = {}
_GIT_ROOT = Path(tempfile.gettempdir()) / "devpilot_git_workspaces"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _collect_project_files(user: AuthenticatedUser, project_id: str) -> list[dict[str, Any]]:
    storage_service.get_project(user.user_id, project_id, access_token=user.access_token)
    tree = storage_service.get_project_tree(user.user_id, project_id, access_token=user.access_token)
    out: list[dict[str, Any]] = []

    def _walk(nodes: list) -> None:
        for n in nodes:
            if not n.is_folder and not is_excluded_path(n.path):
                f = storage_service.get_file(
                    user.user_id, project_id, n.id, access_token=user.access_token
                )
                out.append({"id": f.id, "path": f.path, "name": f.name, "content": f.content, "version": f.version})
            if n.children:
                _walk(n.children)

    _walk(tree)
    return out


# ----------------------------------------------------------------------
# 1. Workspace Search
# ----------------------------------------------------------------------
class SearchRequest(BaseModel):
    project_id: str
    query: str = Field(..., min_length=1, max_length=500)
    case_sensitive: bool = False
    whole_word: bool = False
    use_regex: bool = False
    extension_filter: Optional[str] = None


@router.post("/search")
def search_project(
    payload: SearchRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    flags = 0 if payload.case_sensitive else re.IGNORECASE
    pattern_str = payload.query if payload.use_regex else re.escape(payload.query)
    if payload.whole_word:
        pattern_str = rf"\b{pattern_str}\b"
    try:
        regex = re.compile(pattern_str, flags)
    except re.error as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid regex: {exc}")

    files = _collect_project_files(user, payload.project_id)
    results: list[dict[str, Any]] = []
    total_matches = 0

    for f in files:
        if payload.extension_filter and not f["name"].lower().endswith(payload.extension_filter.lower()):
            continue
        file_matches: list[dict[str, Any]] = []
        for line_no, line_text in enumerate(f["content"].splitlines(), start=1):
            for m in regex.finditer(line_text):
                file_matches.append(
                    {
                        "line": line_no,
                        "column": m.start() + 1,
                        "preview": line_text.strip()[:160],
                        "match": m.group(0),
                    }
                )
        if file_matches:
            total_matches += len(file_matches)
            results.append({"file_id": f["id"], "file_path": f["path"], "matches": file_matches})

    return {"total_matches": total_matches, "files": results}


# ----------------------------------------------------------------------
# 2. Git Source Control (Isolated Per-Project Git Adapter)
# ----------------------------------------------------------------------
def _git_dir(user_id: str, project_id: str) -> Path:
    safe_user = re.sub(r"[^a-zA-Z0-9_-]", "_", user_id)
    safe_proj = re.sub(r"[^a-zA-Z0-9_-]", "_", project_id)
    return _GIT_ROOT / safe_user / safe_proj


def _run_git(cwd: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=10,
    )


def _sync_files_to_git_dir(user: AuthenticatedUser, project_id: str) -> Path:
    repo = _git_dir(user.user_id, project_id)
    repo.mkdir(parents=True, exist_ok=True)
    for f in _collect_project_files(user, project_id):
        clean = validate_relative_path(f["path"])
        target = (repo / clean).resolve()
        if not str(target).startswith(str(repo.resolve())):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f["content"], encoding="utf-8")
    return repo


class GitFileAction(BaseModel):
    project_id: str
    file_path: str


class GitCommitRequest(BaseModel):
    project_id: str
    message: str = Field(..., min_length=1, max_length=500)


@router.get("/git/status")
def git_status(
    project_id: str = Query(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    repo = _sync_files_to_git_dir(user, project_id)
    if not (repo / ".git").exists():
        return {"initialized": False, "branch": None, "changes": []}

    branch_res = _run_git(repo, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch = branch_res.stdout.strip() or "main"
    st_res = _run_git(repo, ["status", "--porcelain"])
    changes: list[dict[str, Any]] = []
    for line in st_res.stdout.splitlines():
        if len(line) < 4:
            continue
        x, y, path = line[0], line[1], line[3:].strip()
        changes.append(
            {
                "path": path,
                "staged": x not in (" ", "?"),
                "unstaged": y != " " or x == "?",
                "status": "untracked" if x == "?" else ("modified" if "M" in (x, y) else "added"),
            }
        )
    return {"initialized": True, "branch": branch, "changes": changes}


@router.post("/git/init")
def git_init(
    project_id: str = Query(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    repo = _sync_files_to_git_dir(user, project_id)
    _run_git(repo, ["init", "-b", "main"])
    _run_git(repo, ["config", "user.name", "DevPilot User"])
    _run_git(repo, ["config", "user.email", "user@devpilot.local"])
    return {"initialized": True, "branch": "main"}


@router.post("/git/stage")
def git_stage(
    payload: GitFileAction,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    repo = _sync_files_to_git_dir(user, payload.project_id)
    clean = validate_relative_path(payload.file_path)
    _run_git(repo, ["add", "--", clean])
    return {"status": "staged", "path": clean}


@router.post("/git/unstage")
def git_unstage(
    payload: GitFileAction,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    repo = _sync_files_to_git_dir(user, payload.project_id)
    clean = validate_relative_path(payload.file_path)
    _run_git(repo, ["reset", "HEAD", "--", clean])
    return {"status": "unstaged", "path": clean}


@router.post("/git/commit")
def git_commit(
    payload: GitCommitRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    repo = _sync_files_to_git_dir(user, payload.project_id)
    msg = payload.message.strip()
    if not msg:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Commit message cannot be empty.")
    res = _run_git(repo, ["commit", "-m", msg])
    if res.returncode != 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=res.stderr.strip() or res.stdout.strip() or "Nothing staged to commit.",
        )
    return {"status": "committed", "message": msg}


@router.get("/git/log")
def git_log(
    project_id: str = Query(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[dict[str, str]]:
    repo = _sync_files_to_git_dir(user, project_id)
    if not (repo / ".git").exists():
        return []
    res = _run_git(repo, ["log", "-n", "20", "--pretty=format:%H|%an|%aI|%s"])
    if res.returncode != 0:
        return []
    commits: list[dict[str, str]] = []
    for line in res.stdout.splitlines():
        parts = line.split("|", 3)
        if len(parts) == 4:
            commits.append({"hash": parts[0][:8], "author": parts[1], "date": parts[2], "message": parts[3]})
    return commits


@router.get("/git/diff")
def git_diff(
    project_id: str = Query(...),
    file_path: str = Query(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    repo = _sync_files_to_git_dir(user, project_id)
    clean = validate_relative_path(file_path)
    res = _run_git(repo, ["diff", "--", clean])
    return {"file_path": clean, "diff": res.stdout}


# ----------------------------------------------------------------------
# 3. Project Change History & Version Restoration
# ----------------------------------------------------------------------
def record_project_history(
    owner_id: str,
    project_id: str,
    file_id: str | None,
    file_path: str,
    version: int,
    change_type: str,
    change_source: str,
    previous_content: str,
    new_content: str,
) -> dict[str, Any]:
    if is_excluded_path(file_path):
        return {}
    entry = {
        "id": str(uuid.uuid4()),
        "project_id": project_id,
        "owner_id": owner_id,
        "file_id": file_id,
        "file_path": file_path,
        "version": version,
        "change_type": change_type,
        "change_source": change_source,
        "previous_content": previous_content,
        "new_content": new_content,
        "created_at": _now(),
    }
    _PROJECT_HISTORY.setdefault(project_id, []).insert(0, entry)
    return entry


@router.get("/history/{project_id}")
def get_project_history(
    project_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[dict[str, Any]]:
    storage_service.get_project(user.user_id, project_id, access_token=user.access_token)
    return [h for h in _PROJECT_HISTORY.get(project_id, []) if h["owner_id"] == user.user_id]


@router.post("/history/{project_id}/restore/{history_id}")
def restore_project_version(
    project_id: str,
    history_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    storage_service.get_project(user.user_id, project_id, access_token=user.access_token)
    entry = next(
        (h for h in _PROJECT_HISTORY.get(project_id, []) if h["id"] == history_id and h["owner_id"] == user.user_id),
        None,
    )
    if not entry or not entry.get("file_id"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History entry not found.")

    current = storage_service.get_file(
        user.user_id, project_id, entry["file_id"], access_token=user.access_token
    )
    updated = storage_service.save_file_content(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=entry["file_id"],
        payload=FileSaveContent(content=entry["previous_content"], version=current.version),
        access_token=user.access_token,
    )
    record_project_history(
        owner_id=user.user_id,
        project_id=project_id,
        file_id=updated.id,
        file_path=updated.path,
        version=updated.version,
        change_type="restore",
        change_source="restore",
        previous_content=current.content,
        new_content=updated.content,
    )
    return {"status": "restored", "file_id": updated.id, "version": updated.version, "content": updated.content}


# ----------------------------------------------------------------------
# 4. Per-User Workspace State Persistence
# ----------------------------------------------------------------------
class WorkspaceStatePayload(BaseModel):
    last_project_id: Optional[str] = None
    open_tabs: list[str] = Field(default_factory=list)
    active_file_id: Optional[str] = None
    bottom_open: bool = False
    bottom_tab: str = "output"
    sidebar_view: str = "explorer"


@router.get("/state")
def get_workspace_state(user: AuthenticatedUser = Depends(get_current_user)) -> dict[str, Any]:
    return _WORKSPACE_STATES.get(
        user.user_id,
        {
            "last_project_id": None,
            "open_tabs": [],
            "active_file_id": None,
            "bottom_open": False,
            "bottom_tab": "output",
            "sidebar_view": "explorer",
        },
    )


@router.put("/state")
def save_workspace_state(
    payload: WorkspaceStatePayload,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    state = payload.model_dump()
    _WORKSPACE_STATES[user.user_id] = state
    return state
