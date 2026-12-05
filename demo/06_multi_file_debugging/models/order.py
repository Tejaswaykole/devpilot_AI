from dataclasses import dataclass


@dataclass
class Order:
    id: str
    subtotal: float
    discount_pct: float
    total: float = 0.0
