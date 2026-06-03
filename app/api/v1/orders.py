from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import OrderItemResponse, OrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


def get_order_repository(db: AsyncSession = Depends(get_db)) -> OrderRepository:
    return OrderRepository(db)


@router.get("/{order_number}", response_model=OrderResponse)
async def get_order(
    order_number: str,
    email: str = Query(min_length=3, max_length=320),
    repository: OrderRepository = Depends(get_order_repository)
) -> OrderResponse:
    order = await repository.get_order_by_number_and_email(
        order_number=order_number,
        email=email
    )

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )
    
    return OrderResponse(
        order_id=order.id,
        order_number=order.order_number,
        status=order.order_status,
        payment_status=order.payment_status,
        customer_email=order.customer_email,
        shipping_address=order.shipping_address,
        currency=order.currency,
        subtotal=order.subtotal,
        discount_total=order.discount_total,
        shipping_total=order.shipping_total,
        tax_total=order.tax_total,
        grand_total=order.grand_total,
        items=[
            OrderItemResponse(
                product_id=item.product_id,
                product_name=item.product_name,
                product_sku=item.product_sku,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ],
    )