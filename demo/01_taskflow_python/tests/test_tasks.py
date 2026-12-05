from pathlib import Path
import pytest
from storage import JsonTaskStorage
from task_manager import TaskManager, TaskNotFoundError


def test_task_lifecycle(tmp_path: Path):
    mgr = TaskManager(JsonTaskStorage(tmp_path / "tasks.json"))
    t = mgr.create_task("Write tests")
    assert t.id == 1
    assert mgr.complete_task(t.id).status == "completed"
    mgr.delete_task(t.id)
    assert mgr.list_tasks() == []

    with pytest.raises(TaskNotFoundError):
        mgr.delete_task(999)
