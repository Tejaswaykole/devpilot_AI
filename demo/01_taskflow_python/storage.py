import json
from pathlib import Path
from models import Task


class JsonTaskStorage:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[Task]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [Task(**item) for item in raw]

    def save(self, tasks: list[Task]) -> None:
        self.path.write_text(
            json.dumps([t.to_dict() for t in tasks], indent=2),
            encoding="utf-8",
        )
