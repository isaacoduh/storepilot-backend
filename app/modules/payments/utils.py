from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote

from app.modules.orders.models import Order

def money_to_cents(amount: Decimal) -> int:
    return int(
        (amount * Decimal("100")).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def build_return_url(template: str, order: Order) -> str:
    return (
        template.replace("{order_id}", str(order.id))
        .replace("{order_number}", quote(order.order_number))
        .replace("{customer_email}", quote(order.customer_email))
    )

def build_stripe_line_items(order: Order) -> list[dict]:
    subtotal_cents = money_to_cents(order.subtotal)
    discount_cents = money_to_cents(order.discount_total)
    payable_item_cents = max(subtotal_cents - discount_cents, 0)

    line_items:  list[dict] = []

    if subtotal_cents > 0 and payable_item_cents > 0:
        remaining = payable_item_cents

        for index, item in enumerate(order.items):
            line_total_cents = money_to_cents(item.line_total)
            
            if index == len(order.items) - 1:
                amount_cents = remaining
            else:
                amount_cents = (line_total_cents * payable_item_cents) // subtotal_cents
                remaining -= amount_cents
            
            if amount_cents <= 0:
                continue

            line_items.append(
                build_stripe_line_item(
                    name=f"{item.product_name} x {item.quantity}",
                    amount_cents=amount_cents,
                    currency=order.currency
                )
            )
    
    if order.shipping_total > 0:
        line_items.append(
            build_stripe_line_item(
                name="Shipping",
                amount_cents=money_to_cents(order.shipping_total),
                currency=order.currency
            )
        )
    
    if order.tax_total > 0:
        line_items.append(
            build_stripe_line_item(
                name="Tax",
                amount_cents=money_to_cents(order.tax_total),
                currency=order.currency
            )
        )

    return line_items

def build_stripe_line_item(
    *,
    name: str,
    amount_cents: int,
    currency: str
) -> dict:
    return {
        "price_data": {
            "currency": currency.lower(),
            "product_data": {"name": name},
            "unit_amount": amount_cents
        },
        "quantity": 1
    }

def string_or_none(value: object) -> str | None:
    return str(value) if value is not None else None