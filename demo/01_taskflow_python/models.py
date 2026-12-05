from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


@dataclass
class Task:
    id: int
    title: str
    status: str = "pending"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict:
        return asdict(self)
