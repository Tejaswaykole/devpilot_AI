from models import Task
from storage import JsonTaskStorage
from validators import validate_status, validate_title


class TaskNotFoundError(LookupError):
    """Raised when a task ID does not exist."""


class TaskManager:
    def __init__(self, storage: JsonTaskStorage) -> None:
        self.storage = storage

    def create_task(self, title: str) -> Task:
        clean_title = validate_title(title)
        tasks = self.storage.load()
        next_id = max((t.id for t in tasks), default=0) + 1
        task = Task(id=next_id, title=clean_title)
        tasks.append(task)
        self.storage.save(tasks)
        return task

    def list_tasks(self) -> list[Task]:
        return self.storage.load()

    def update_status(self, task_id: int, status: str) -> Task:
        clean_status = validate_status(status)
        tasks = self.storage.load()
        for t in tasks:
            if t.id == task_id:
                t.status = clean_status
                self.storage.save(tasks)
                return t
        raise TaskNotFoundError(f"Task {task_id} not found.")

    def complete_task(self, task_id: int) -> Task:
        return self.update_status(task_id, "completed")

    def delete_task(self, task_id: int) -> None:
        tasks = self.storage.load()
        remaining = [t for t in tasks if t.id != task_id]
        if len(remaining) == len(tasks):
            raise TaskNotFoundError(f"Task {task_id} not found.")
        self.storage.save(remaining)
