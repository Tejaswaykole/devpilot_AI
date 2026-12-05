from dataclasses import dataclass


@dataclass
class User:
    id: int
    name: str


def get_user_display(user: User) -> str:
    return user.username  # AttributeError: 'User' has no attribute 'username'


def get_user_role(roles: dict[str, str], user_id: str) -> str:
    return roles[user_id]  # KeyError when user_id is missing


def get_user_score_input() -> dict:
    return {"name": "Alice", "score": "95"}  # String instead of int
