from fastapi import APIRouter, Depends, Query

from pydantic import BaseModel
from app.core.rate_limit import ai_rate_limiter
from app.core.security import AuthenticatedUser, get_current_user
from app.models.debugging import (
    ChangeHistoryRecord,
    InvestigationRequest,
    InvestigationResult,
    PatchApplyRequest,
    PatchGenerateRequest,
    PatchProposal,
)
from app.services.code_intelligence import analyze_source_file
from app.services.debugging_service import debugging_service

router = APIRouter(prefix="/api/v1/debugging", tags=["debugging"])


class StaticReviewRequest(BaseModel):
    file_path: str
    content: str
    language: str | None = None


@router.post("/static-review")
def static_review(
    payload: StaticReviewRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    analysis = analyze_source_file(payload.file_path, payload.content, payload.language)
    issues: list[dict] = [
        {"line": s.line, "severity": "error", "message": f"SyntaxError: {s.message}"}
        for s in analysis.syntax_issues
    ]
    for idx, line in enumerate(payload.content.splitlines(), start=1):
        if "TODO" in line or "FIXME" in line:
            issues.append({"line": idx, "severity": "warning", "message": "Unresolved TODO/FIXME comment"})
    return {
        "file_path": payload.file_path,
        "language": analysis.language,
        "parser_supported": analysis.parser_supported,
        "symbols_count": len(analysis.symbols),
        "imports_count": len(analysis.imports),
        "issues": issues,
    }


@router.post("/investigate", response_model=InvestigationResult)
async def investigate_error(
    payload: InvestigationRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> InvestigationResult:
    ai_rate_limiter.check(user.user_id)
    return await debugging_service.investigate_error(
        owner_id=user.user_id, payload=payload, access_token=user.access_token
    )


@router.post("/patches/generate", response_model=PatchProposal)
async def generate_patch(
    payload: PatchGenerateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> PatchProposal:
    ai_rate_limiter.check(user.user_id)
    return await debugging_service.generate_patch(
        owner_id=user.user_id, payload=payload, access_token=user.access_token
    )


@router.post("/patches/validate")
def validate_patch(
    patch: PatchProposal,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    debugging_service.validate_patch(
        owner_id=user.user_id, patch=patch, access_token=user.access_token
    )
    return {"patch_id": patch.patch_id, "status": "valid"}


@router.post("/patches/apply", response_model=ChangeHistoryRecord)
def apply_patch(
    payload: PatchApplyRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ChangeHistoryRecord:
    return debugging_service.apply_patch(
        owner_id=user.user_id, payload=payload, access_token=user.access_token
    )


@router.post("/patches/{patch_id}/reject")
def reject_patch(
    patch_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    return debugging_service.reject_patch(patch_id)


@router.get("/history", response_model=list[ChangeHistoryRecord])
def list_history(
    project_id: str = Query(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[ChangeHistoryRecord]:
    return debugging_service.list_history(
        owner_id=user.user_id, project_id=project_id, access_token=user.access_token
    )


@router.get("/history/{change_id}", response_model=ChangeHistoryRecord)
def get_change(
    change_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ChangeHistoryRecord:
    return debugging_service.get_change(
        owner_id=user.user_id, change_id=change_id, access_token=user.access_token
    )


@router.post("/history/{change_id}/rollback", response_model=ChangeHistoryRecord)
def rollback_change(
    change_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ChangeHistoryRecord:
    return debugging_service.rollback_change(
        owner_id=user.user_id, change_id=change_id, access_token=user.access_token
    )
