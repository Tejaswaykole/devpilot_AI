from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ExecutionStrategy(str, Enum):
    INTERPRETER = "interpreter"
    NODE_SUBPROCESS = "node_subprocess"
    TS_NODE = "ts_node"
    BROWSER_PREVIEW = "browser_preview"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    STOPPED = "stopped"
    UNAVAILABLE = "unavailable"


class StreamType(str, Enum):
    STDOUT = "stdout"
    STDERR = "stderr"
    SYSTEM = "system"


class ResourceRequirements(BaseModel):
    memory_mb: int = Field(default=256, ge=32, le=2048)
    cpu_cores: float = Field(default=0.5, gt=0.0, le=4.0)
    network_enabled: bool = False


class RuntimeDefinition(BaseModel):
    language_id: str
    display_name: str
    extensions: list[str]
    executable: Optional[str] = None
    strategy: ExecutionStrategy
    entry_point_rules: list[str] = Field(default_factory=list)
    default_timeout_seconds: int = 10
    max_output_bytes: int = 65536
    resources: ResourceRequirements = Field(default_factory=ResourceRequirements)
    available: bool = False


class ExecutionRequest(BaseModel):
    project_id: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1, max_length=512)
    language: Optional[str] = None
    timeout: Optional[int] = Field(default=None, ge=1, le=300)


class ExecutionSession(BaseModel):
    session_id: str
    user_id: str
    project_id: str
    file_path: str
    runtime: str
    status: ExecutionStatus
    exit_code: Optional[int] = None
    timeout_seconds: int
    started_at: datetime
    completed_at: Optional[datetime] = None


class ExecutionOutput(BaseModel):
    session_id: str
    stream_type: StreamType
    content: str
    timestamp: datetime


class RuntimeErrorEvent(BaseModel):
    session_id: str
    runtime: str
    error_type: str
    message: str
    file_path: str
    line: Optional[int] = None
    column: Optional[int] = None
    stack_trace: Optional[str] = None
    timestamp: datetime
