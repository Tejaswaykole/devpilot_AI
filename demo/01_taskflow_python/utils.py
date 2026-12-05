def format_task_line(task_id: int, title: str, status: str) -> str:
    return f"[{task_id}] ({status}) {title}"
