from models.order import Order
from services.order_service import checkout


def main() -> None:
    order = Order(id="ORD-101", subtotal=50.0, discount_pct=10.0)
    print(checkout(order))


if __name__ == "__main__":
    main()
