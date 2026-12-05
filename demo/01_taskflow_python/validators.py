from config import MAX_TITLE_LENGTH


class ValidationError(ValueError):
    """Raised when task input fails validation."""


def validate_title(title: str) -> str:
    cleaned = title.strip()
    if not cleaned:
        raise ValidationError("Task title cannot be empty.")
    if len(cleaned) > MAX_TITLE_LENGTH:
        raise ValidationError(f"Task title exceeds {MAX_TITLE_LENGTH} characters.")
    return cleaned


def validate_status(status: str) -> str:
    allowed = {"pending", "in_progress", "completed"}
    if status not in allowed:
        raise ValidationError(f"Invalid status '{status}'. Must be one of {sorted(allowed)}.")
    return status
