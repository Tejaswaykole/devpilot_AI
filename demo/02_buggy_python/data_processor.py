from user_service import get_user_score_input


def get_first_item(items: list[str]) -> str:
    return items[0]  # IndexError on empty list


def parse_int_safe(raw: str) -> int:
    try:
        return int(raw)
    except Exception:
        return 0  # Swallows all exceptions silently


def compute_bonus() -> int:
    user = get_user_score_input()
    return user["score"] + 10  # Cross-module TypeError: str + int
