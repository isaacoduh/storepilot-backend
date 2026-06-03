import logging
from dataclasses import dataclass

from app.modules.orders.models import Order

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailMessage:
    to_email: str
    subject: str
    text_body: str


class ConsoleEmailSender:
    async def send(self, message: EmailMessage) -> None:
        logger.info(
            "email_send",
            extra={
                "to_email": message.to_email,
                "subject": message.subject,
                "body": message.text_body,
            },
        )


class EmailService:
    def __init__(self, sender: ConsoleEmailSender | None = None) -> None:
        self.sender = sender or ConsoleEmailSender()

    async def send_order_confirmation(self, order: Order) -> None:
        await self.sender.send(
            EmailMessage(
                to_email=order.customer_email,
                subject=f"Order confirmation {order.order_number}",
                text_body=(
                    f"Thanks for your order {order.order_number}. "
                    f"Payment is confirmed and total is "
                    f"{order.currency} {order.grand_total}."
                ),
            )
        )

    async def send_order_status_update(self, order: Order) -> None:
        await self.sender.send(
            EmailMessage(
                to_email=order.customer_email,
                subject=f"Order {order.order_number} is now {order.order_status}",
                text_body=(
                    f"Your order {order.order_number} status is now "
                    f"{order.order_status}."
                ),
            )
        )
