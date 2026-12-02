"""Small helpers shared by the screens: money, whole numbers, and the receipt text."""
from decimal import Decimal, InvalidOperation

STORE_NAME = "QuickMart"


def peso(amount):
    return f"₱{Decimal(amount):,.2f}"


def parse_money(text, what="Amount"):
    """'1,250.50' or '₱25' -> Decimal. ValueError with a readable sentence when it is not a price."""
    cleaned = text.replace(",", "").replace("₱", "").strip()
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"{what} must be a number, for example 25.50.") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"{what} must be a number of 0 or more.")
    if value.as_tuple().exponent < -2:
        raise ValueError(f"{what} can have at most 2 decimal places.")
    if value > Decimal("99999999.99"):
        raise ValueError(f"{what} is too large.")
    return value


def parse_whole_number(text, what="Quantity"):
    try:
        value = int(text.strip())
    except ValueError:
        raise ValueError(f"{what} must be a whole number, for example 24.") from None
    if value < 0:
        raise ValueError(f"{what} cannot be negative.")
    if value > 2_147_483_647:
        raise ValueError(f"{what} is too large.")
    return value


def required(text, what, max_length):
    text = text.strip()
    if not text:
        raise ValueError(f"{what} is required.")
    if len(text) > max_length:
        raise ValueError(f"{what} must be at most {max_length} characters.")
    return text


def receipt_text(sale, items, width=38):
    """The receipt as plain text (shown in a Text box, easy to print or save later).
        sale  {sale_id, sale_date, cashier, total_amount, amount_received, change_amount}
        items [{product_name, quantity, unit_price}, ...]"""
    def row(left, right):
        return left[: width - 14].ljust(width - 14) + right.rjust(14)

    lines = [STORE_NAME.center(width),
             f"Sale #{sale['sale_id']}  {sale['sale_date']:%Y-%m-%d %H:%M}".center(width),
             f"Cashier: {sale['cashier']}".center(width),
             "-" * width]
    for item in items:
        lines.append(row(f"{item['quantity']} x {item['product_name']}", peso(item["quantity"] * item["unit_price"])))
    lines += ["-" * width,
              row("TOTAL", peso(sale["total_amount"])),
              row("Cash", peso(sale["amount_received"])),
              row("Change", peso(sale["change_amount"])),
              "", "Thank you!".center(width)]
    return "\n".join(lines)
