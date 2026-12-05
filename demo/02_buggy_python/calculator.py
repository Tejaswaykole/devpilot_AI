def add_numbers(a: int, b: int) -> int:
    return a + b


def trigger_type_error() -> int:
    return "10" + 5  # type: ignore[operator]


def calculate_discount(price: float, percent: float) -> float:
    # Bug: subtracts percent directly instead of price * (percent / 100)
    return price - percent


def calculate_total(price: float, quantity: int) -> float:
    # Bug: missing validation for negative quantity
    return price * quantity
