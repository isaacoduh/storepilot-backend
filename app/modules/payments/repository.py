from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payments.models import StripeWebhookEvent

class PaymentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def ensure_webhook_event_for_processing(
        self,
        *,
        stripe_event_id: str,
        event_type: str,
        payload: dict
    ) -> StripeWebhookEvent:
        statement = (
            insert(StripeWebhookEvent)
            .values(
                stripe_event_id=stripe_event_id,
                event_type=event_type,
                payload=payload
            ).on_conflict_do_nothing(index_elements=["stripe_event_id"])
        )

        await self.db.execute(statement)

        result = await self.db.execute(
            select(StripeWebhookEvent)
            .where(StripeWebhookEvent.stripe_event_id == stripe_event_id)
            .with_for_update()
        )

        return result.scalar_one()
    
    async def mark_webhook_event_processed(
        self,
        event: StripeWebhookEvent
    ) -> StripeWebhookEvent:
        event.processed = True
        event.processed_at = datetime.now(UTC)

        await self.db.flush()

        return event