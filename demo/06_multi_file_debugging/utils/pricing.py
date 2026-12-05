def compute_total_cents(subtotal: float, discount_pct: float) -> int:
    # Intentional cross-file unit mismatch: returns cents, but caller expects dollars
    discounted = subtotal * (1 - discount_pct / 100.0)
    return int(round(discounted * 100))
