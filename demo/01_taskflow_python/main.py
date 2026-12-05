from config import DEFAULT_DATA_FILE
from storage import JsonTaskStorage
from task_manager import TaskManager
from utils import format_task_line


def main() -> None:
    manager = TaskManager(JsonTaskStorage(DEFAULT_DATA_FILE))
    t = manager.create_task("Review DevPilot AI architecture")
    manager.complete_task(t.id)
    for item in manager.list_tasks():
        print(format_task_line(item.id, item.title, item.status))


if __name__ == "__main__":
    main()
