from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.coupons.models import Coupon

class CouponRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def get_coupon_by_code_for_update(self, code: str) -> Coupon | None:
        result = await self.db.execute(
            select(Coupon)
            .where(Coupon.code == code.upper())
            .with_for_update()
        )

        return result.scalar_one_or_none()
    
    async def get_coupon_by_code(self, code: str) -> Coupon | None:
        result = await self.db.execute(
            select(Coupon).where(Coupon.code == code.upper())
        )

        return result.scalar_one_or_none()