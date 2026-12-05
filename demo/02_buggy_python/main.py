import sys
from calculator import add_numbers, calculate_discount, calculate_total, trigger_type_error
from data_processor import compute_bonus, get_first_item, parse_int_safe
from user_service import User, get_user_display, get_user_role


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    if mode == "baseline":
        print("Baseline OK:", add_numbers(2, 3))
    elif mode == "attr":
        print(get_user_display(User(id=1, name="Alice")))
    elif mode == "type":
        print(trigger_type_error())
    elif mode == "index":
        print(get_first_item([]))
    elif mode == "key":
        print(get_user_role({"1": "admin"}, "99"))
    elif mode == "calc":
        print("Discounted:", calculate_discount(100.0, 20.0))
    elif mode == "validation":
        print("Total:", calculate_total(10.0, -3))
    elif mode == "exception":
        print("Parsed:", parse_int_safe("abc"))
    elif mode == "cross":
        print("Bonus:", compute_bonus())


if __name__ == "__main__":
    main()
