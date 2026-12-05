# Multi-File Debugging (Demo 06)
Order & payment app with a cross-file bug: `pricing.py` returns cents (`int`) while `payment_service.py` expects dollars (`float`), causing a 100x overcharge. Fixing it requires updating `pricing.py` and `order_service.py` / `payment_service.py`.
