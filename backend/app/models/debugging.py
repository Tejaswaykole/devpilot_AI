from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ExplanationMode(str, Enum):
    BEGINNER = "beginner"
    PROFESSIONAL = "professional"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ChangeStatus(str, Enum):
    PENDING = "pending"
    APPLIED = "applied"
    REJECTED = "rejected"
    ROLLED_BACK = "rolled_back"


class InvestigationRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    error_message: str = Field(..., min_length=1, max_length=12000)
    file_path: Optional[str] = None
    line: Optional[int] = Field(default=None, ge=1)
    stack_trace: Optional[str] = Field(default=None, max_length=12000)
    mode: ExplanationMode = ExplanationMode.PROFESSIONAL


class InvestigationResult(BaseModel):
    investigation_id: str
    error_summary: str
    error_category: str
    root_cause: str
    affected_files: list[str]
    reasoning: str
    suggested_solutions: list[str]
    confidence: str
    recommended_next_action: str
    mode: ExplanationMode


class FilePatch(BaseModel):
    file_path: str = Field(..., min_length=1, max_length=512)
    original_content: str
    replacement_content: str
    change_description: str = ""


class PatchProposal(BaseModel):
    patch_id: str
    project_id: str
    explanation: str
    risk_level: RiskLevel = RiskLevel.MEDIUM
    expected_outcome: str = ""
    files: list[FilePatch] = Field(..., min_length=1)


class PatchGenerateRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    prompt: str = Field(..., min_length=1, max_length=8000)
    active_file_path: Optional[str] = None
    error_message: Optional[str] = None


class PatchApplyRequest(BaseModel):
    patch: PatchProposal
    approved_files: list[str] = Field(..., min_length=1)
    explicit_approval: bool = False
    conversation_id: Optional[str] = None


class AppliedFileSnapshot(BaseModel):
    file_id: str
    file_path: str
    previous_content: str
    new_content: str
    previous_version: int
    new_version: int


class ChangeHistoryRecord(BaseModel):
    change_id: str
    project_id: str
    owner_id: str
    conversation_id: Optional[str] = None
    patch_id: str
    explanation: str
    risk_level: RiskLevel
    status: ChangeStatus
    file_changes: list[AppliedFileSnapshot]
    created_at: datetime
