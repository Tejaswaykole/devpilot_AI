from fastapi import APIRouter, Depends

from app.code_score.models import CodeScoreReport, CodeScoreRequest, EvaluationMode
from app.code_score.rules import ANALYZER_VERSIONS, DIMENSION_CONFIG, RULESET_VERSION, SEVERITY_DEDUCTIONS
from app.code_score.scoring_engine import code_score_engine
from app.core.rate_limit import ai_rate_limiter
from app.core.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/api/v1/code-score", tags=["code-score"])


@router.get("/rules")
def get_rules() -> dict:
    return {
        "ruleset_version": RULESET_VERSION,
        "analyzer_versions": ANALYZER_VERSIONS,
        "dimensions": DIMENSION_CONFIG,
        "severity_deductions": {k.value: v for k, v in SEVERITY_DEDUCTIONS.items()},
    }


@router.post("/evaluate", response_model=CodeScoreReport)
async def evaluate_project(
    payload: CodeScoreRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> CodeScoreReport:
    if payload.mode == EvaluationMode.AI_ASSISTED:
        ai_rate_limiter.check(user.user_id)
        return await code_score_engine.evaluate_ai_assisted(
            owner_id=user.user_id, payload=payload, access_token=user.access_token
        )
    return code_score_engine.evaluate_static(
        owner_id=user.user_id, payload=payload, access_token=user.access_token
    )


@router.get("/history/{project_id}", response_model=list[CodeScoreReport])
def get_score_history(
    project_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> list[CodeScoreReport]:
    return code_score_engine.list_history(owner_id=user.user_id, project_id=project_id)
