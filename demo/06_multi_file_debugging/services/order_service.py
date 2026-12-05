from models.order import Order
from services.payment_service import charge_card
from utils.pricing import compute_total_cents


def checkout(order: Order) -> dict:
    order.total = compute_total_cents(order.subtotal, order.discount_pct)
    return charge_card(order.id, order.total)
