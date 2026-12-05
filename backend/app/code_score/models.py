from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class EvaluationMode(str, Enum):
    STATIC = "static"
    AI_ASSISTED = "ai_assisted"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DimensionStatus(str, Enum):
    EVALUATED = "evaluated"
    NOT_APPLICABLE = "not_applicable"
    UNAVAILABLE = "unavailable"


class CodeScoreFinding(BaseModel):
    rule_id: str
    dimension: str
    severity: Severity
    file_path: str
    line: Optional[int] = None
    message: str
    recommendation: str
    confidence: str = "high"


class DimensionScore(BaseModel):
    id: str
    name: str
    status: DimensionStatus
    score: float
    max_score: float
    findings_count: int = 0
    positive_observations: list[str] = Field(default_factory=list)


class CodeScoreReport(BaseModel):
    evaluation_id: str
    project_id: str
    owner_id: str
    mode: EvaluationMode
    overall_score: float
    ruleset_version: str
    analyzer_versions: dict[str, str]
    model_name: Optional[str] = None
    dimensions: list[DimensionScore]
    findings: list[CodeScoreFinding]
    created_at: datetime


class CodeScoreRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    mode: EvaluationMode = EvaluationMode.STATIC
    problem_statement: Optional[str] = Field(default=None, max_length=4000)
