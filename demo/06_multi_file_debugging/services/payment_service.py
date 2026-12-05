def charge_card(order_id: str, amount_dollars: float) -> dict:
    return {"order_id": order_id, "charged_dollars": amount_dollars, "status": "paid"}
