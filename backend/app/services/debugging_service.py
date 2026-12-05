from datetime import datetime, timezone
import json
import uuid
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.security import validate_relative_path
from app.models.debugging import (
    AppliedFileSnapshot,
    ChangeHistoryRecord,
    ChangeStatus,
    ExplanationMode,
    FilePatch,
    InvestigationRequest,
    InvestigationResult,
    PatchApplyRequest,
    PatchGenerateRequest,
    PatchProposal,
    RiskLevel,
)
from app.api.workspace import record_project_history
from app.models.schemas import FileSaveContent
from app.services.context_engine import build_context_package, is_excluded_path
from app.services.groq_client import groq_client
from app.services.storage import storage_service
from app.services.supabase_rest import supabase_rest


def _is_demo_token(access_token: str | None) -> bool:
    if not access_token or not settings.demo_auth_enabled:
        return False
    import jwt as _jwt
    try:
        return _jwt.decode(access_token, options={"verify_signature": False}).get("iss") == "devpilot-demo"
    except Exception:
        return False


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _flatten_tree(nodes: list) -> dict[str, str]:
    """Map relative file_path -> file_id from FileTreeNode list."""
    result: dict[str, str] = {}
    for n in nodes:
        if not n.is_folder:
            result[n.path] = n.id
        if n.children:
            result.update(_flatten_tree(n.children))
    return result


class DebuggingService:
    def __init__(self) -> None:
        self._history: dict[str, ChangeHistoryRecord] = {}
        self._rejected_patches: set[str] = set()

    def reset(self) -> None:
        self._history.clear()
        self._rejected_patches.clear()

    async def investigate_error(
        self,
        owner_id: str,
        payload: InvestigationRequest,
        access_token: str | None = None,
    ) -> InvestigationResult:
        storage_service.get_project(owner_id, payload.project_id, access_token=access_token)
        ctx = build_context_package(
            owner_id=owner_id,
            project_id=payload.project_id,
            query=f"{payload.error_message} {payload.file_path or ''}",
            access_token=access_token,
        )
        mode_instruction = (
            "Use BEGINNER mode: explain in simple language, explain the concept, and give clear steps."
            if payload.mode == ExplanationMode.BEGINNER
            else "Use PROFESSIONAL mode: concise root-cause analysis, trade-offs, and regression risks."
        )
        system_prompt = (
            "You are DevPilot AI Debugging Investigator. "
            "Distinguish verified facts from assumptions. Never fabricate line numbers or files. "
            f"{mode_instruction}\n\n{ctx.context_text}"
        )
        user_prompt = (
            f"Error: {payload.error_message}\n"
            f"File: {payload.file_path or 'Unknown'} Line: {payload.line or 'Unknown'}\n"
            f"Stack Trace:\n{payload.stack_trace or 'None'}"
        )
        res = await groq_client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
        return InvestigationResult(
            investigation_id=str(uuid.uuid4()),
            error_summary=payload.error_message.splitlines()[0][:200],
            error_category="RuntimeError",
            root_cause=res["content"],
            affected_files=[payload.file_path] if payload.file_path else [r["path"] for r in ctx.referenced_files[:3]],
            reasoning=res["content"],
            suggested_solutions=["Review the root cause above and generate a patch if ready."],
            confidence="medium",
            recommended_next_action="Generate Patch",
            mode=payload.mode,
        )

    async def generate_patch(
        self,
        owner_id: str,
        payload: PatchGenerateRequest,
        access_token: str | None = None,
    ) -> PatchProposal:
        storage_service.get_project(owner_id, payload.project_id, access_token=access_token)
        ctx = build_context_package(
            owner_id=owner_id,
            project_id=payload.project_id,
            query=f"{payload.prompt} {payload.error_message or ''}",
            access_token=access_token,
        )
        system_prompt = (
            "You are DevPilot AI Patch Generator. Return ONLY valid JSON matching: "
            '{"explanation": "...", "risk_level": "low|medium|high", "expected_outcome": "...", '
            '"files": [{"file_path": "...", "original_content": "...", "replacement_content": "...", "change_description": "..."}]}. '
            "Rules:\n"
            "1. Make minimal, surgical changes that fix ONLY the requested issue.\n"
            "2. Preserve all existing functionality, imports, docstrings, comments, type annotations, and tests.\n"
            "3. Do NOT introduce new issues (no debug print/console.log, no bare except, no eval/exec, no hardcoded secrets, no TODOs).\n"
            "4. Never modify .env or secret files.\n\n"
            f"{ctx.context_text}"
        )
        res = await groq_client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": payload.prompt},
            ]
        )
        try:
            raw = res["content"].strip()
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end != -1 and end > start:
                raw = raw[start : end + 1]
            parsed = json.loads(raw)
            files = [FilePatch(**f) for f in parsed["files"]]
            return PatchProposal(
                patch_id=str(uuid.uuid4()),
                project_id=payload.project_id,
                explanation=parsed.get("explanation", "AI-proposed fix"),
                risk_level=RiskLevel(parsed.get("risk_level", "medium")),
                expected_outcome=parsed.get("expected_outcome", ""),
                files=files,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"AI returned malformed patch structure: {exc}",
            )

    def validate_patch(
        self,
        owner_id: str,
        patch: PatchProposal,
        approved_files: list[str] | None = None,
        access_token: str | None = None,
    ) -> dict[str, tuple[str, int, FilePatch]]:
        """Validate paths, protected files, project membership, and non-stale content."""
        storage_service.get_project(owner_id, patch.project_id, access_token=access_token)
        tree = storage_service.get_project_tree(owner_id, patch.project_id, access_token=access_token)
        path_to_id = _flatten_tree(tree)

        targets = patch.files
        if approved_files is not None:
            approved_set = set(approved_files)
            targets = [f for f in patch.files if f.file_path in approved_set]
            if not targets:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No approved files selected.",
                )

        validated: dict[str, tuple[str, int, FilePatch]] = {}
        for fp in targets:
            clean_path = validate_relative_path(fp.file_path)
            if is_excluded_path(clean_path):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Modifications to protected file '{clean_path}' are forbidden.",
                )
            file_id = path_to_id.get(clean_path)
            if not file_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"File '{clean_path}' does not exist in this project.",
                )
            current = storage_service.get_file(
                owner_id, patch.project_id, file_id, access_token=access_token
            )
            if current.content != fp.original_content:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Stale patch: '{clean_path}' was modified since patch generation.",
                )
            validated[clean_path] = (file_id, current.version, fp)

        return validated

    def apply_patch(
        self,
        owner_id: str,
        payload: PatchApplyRequest,
        access_token: str | None = None,
    ) -> ChangeHistoryRecord:
        if not payload.explicit_approval:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Explicit developer approval is required before applying any AI patch.",
            )

        validated = self.validate_patch(
            owner_id,
            payload.patch,
            approved_files=payload.approved_files,
            access_token=access_token,
        )

        snapshots: list[AppliedFileSnapshot] = []
        try:
            for clean_path, (file_id, prev_version, fp) in validated.items():
                updated = storage_service.save_file_content(
                    owner_id=owner_id,
                    project_id=payload.patch.project_id,
                    file_id=file_id,
                    payload=FileSaveContent(content=fp.replacement_content, version=prev_version),
                    access_token=access_token,
                )
                snapshots.append(
                    AppliedFileSnapshot(
                        file_id=file_id,
                        file_path=clean_path,
                        previous_content=fp.original_content,
                        new_content=fp.replacement_content,
                        previous_version=prev_version,
                        new_version=updated.version,
                    )
                )
                record_project_history(
                    owner_id=owner_id,
                    project_id=payload.patch.project_id,
                    file_id=file_id,
                    file_path=clean_path,
                    version=updated.version,
                    change_type="modify",
                    change_source="ai",
                    previous_content=fp.original_content,
                    new_content=fp.replacement_content,
                )
        except Exception as exc:
            # Atomic rollback of any files already updated in this batch
            for snap in reversed(snapshots):
                try:
                    storage_service.save_file_content(
                        owner_id=owner_id,
                        project_id=payload.patch.project_id,
                        file_id=snap.file_id,
                        payload=FileSaveContent(
                            content=snap.previous_content, version=snap.new_version
                        ),
                        access_token=access_token,
                    )
                except Exception:
                    pass
            if isinstance(exc, HTTPException):
                raise
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Patch application failed; all changes were rolled back.",
            )

        record = ChangeHistoryRecord(
            change_id=str(uuid.uuid4()),
            project_id=payload.patch.project_id,
            owner_id=owner_id,
            conversation_id=payload.conversation_id,
            patch_id=payload.patch.patch_id,
            explanation=payload.patch.explanation,
            risk_level=payload.patch.risk_level,
            status=ChangeStatus.APPLIED,
            file_changes=snapshots,
            created_at=_now(),
        )

        if settings.app_env != "test" and access_token and not _is_demo_token(access_token):
            supabase_rest.insert(
                "ai_change_history",
                access_token,
                {
                    "id": record.change_id,
                    "project_id": record.project_id,
                    "owner_id": record.owner_id,
                    "conversation_id": record.conversation_id,
                    "patch_id": record.patch_id,
                    "explanation": record.explanation,
                    "risk_level": record.risk_level.value,
                    "status": record.status.value,
                    "file_changes": [s.model_dump() for s in record.file_changes],
                },
            )
        else:
            self._history[record.change_id] = record

        return record

    def reject_patch(self, patch_id: str) -> dict[str, str]:
        self._rejected_patches.add(patch_id)
        return {"patch_id": patch_id, "status": "rejected"}

    def list_history(
        self,
        owner_id: str,
        project_id: str,
        access_token: str | None = None,
    ) -> list[ChangeHistoryRecord]:
        storage_service.get_project(owner_id, project_id, access_token=access_token)
        if settings.app_env != "test" and access_token and not _is_demo_token(access_token):
            rows = supabase_rest.select(
                "ai_change_history",
                access_token,
                params={"project_id": f"eq.{project_id}", "select": "*", "order": "created_at.desc"},
            )
            return [
                ChangeHistoryRecord(
                    change_id=r["id"],
                    project_id=r["project_id"],
                    owner_id=r["owner_id"],
                    conversation_id=r.get("conversation_id"),
                    patch_id=r["patch_id"],
                    explanation=r["explanation"],
                    risk_level=RiskLevel(r["risk_level"]),
                    status=ChangeStatus(r["status"]),
                    file_changes=[AppliedFileSnapshot(**fc) for fc in r.get("file_changes", [])],
                    created_at=r["created_at"],
                )
                for r in rows
            ]

        items = [
            h
            for h in self._history.values()
            if h.owner_id == owner_id and h.project_id == project_id
        ]
        items.sort(key=lambda h: h.created_at, reverse=True)
        return items

    def get_change(
        self,
        owner_id: str,
        change_id: str,
        access_token: str | None = None,
    ) -> ChangeHistoryRecord:
        if settings.app_env != "test" and access_token and not _is_demo_token(access_token):
            rows = supabase_rest.select(
                "ai_change_history",
                access_token,
                params={"id": f"eq.{change_id}", "select": "*"},
            )
            if not rows:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Change record not found.")
            r = rows[0]
            return ChangeHistoryRecord(
                change_id=r["id"],
                project_id=r["project_id"],
                owner_id=r["owner_id"],
                conversation_id=r.get("conversation_id"),
                patch_id=r["patch_id"],
                explanation=r["explanation"],
                risk_level=RiskLevel(r["risk_level"]),
                status=ChangeStatus(r["status"]),
                file_changes=[AppliedFileSnapshot(**fc) for fc in r.get("file_changes", [])],
                created_at=r["created_at"],
            )

        rec = self._history.get(change_id)
        if not rec:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Change record not found.")
        if rec.owner_id != owner_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        return rec

    def rollback_change(
        self,
        owner_id: str,
        change_id: str,
        access_token: str | None = None,
    ) -> ChangeHistoryRecord:
        rec = self.get_change(owner_id, change_id, access_token=access_token)
        if rec.status == ChangeStatus.ROLLED_BACK:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This change has already been rolled back.",
            )

        # Verify no newer user edits exist before restoring
        for snap in rec.file_changes:
            current = storage_service.get_file(
                owner_id, rec.project_id, snap.file_id, access_token=access_token
            )
            if current.version != snap.new_version:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Cannot rollback '{snap.file_path}': newer edits exist (version {current.version} != {snap.new_version}).",
                )

        for snap in rec.file_changes:
            storage_service.save_file_content(
                owner_id=owner_id,
                project_id=rec.project_id,
                file_id=snap.file_id,
                payload=FileSaveContent(
                    content=snap.previous_content, version=snap.new_version
                ),
                access_token=access_token,
            )

        rec.status = ChangeStatus.ROLLED_BACK
        if settings.app_env != "test" and access_token and not _is_demo_token(access_token):
            supabase_rest.update(
                "ai_change_history",
                access_token,
                params={"id": f"eq.{change_id}"},
                payload={"status": ChangeStatus.ROLLED_BACK.value},
            )
        return rec


debugging_service = DebuggingService()
