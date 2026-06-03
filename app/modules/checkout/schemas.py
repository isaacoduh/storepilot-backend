from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class CheckoutItemRequest(BaseModel):
    product_id: UUID
    quantity: int = Field(gt=0)


class CheckoutShippingAddress(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    line1: str = Field(min_length=1, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str = Field(min_length=1, max_length=30)
    country: str = Field(min_length=2, max_length=2)

    @field_validator("country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        return value.upper()


class CheckoutRequest(BaseModel):
    items: list[CheckoutItemRequest] = Field(min_length=1)
    coupon_code: str | None = Field(default=None, max_length=50)
    customer_email: EmailStr
    shipping_address: CheckoutShippingAddress

    @field_validator("coupon_code")
    @classmethod
    def normalize_coupon_code(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip().upper()
        return normalized or None


class CheckoutItemResponse(BaseModel):
    product_id: UUID
    product_name: str
    product_sku: str
    quantity: int
    unit_price: Decimal = Field(decimal_places=2)
    line_total: Decimal = Field(decimal_places=2)


class CheckoutResponse(BaseModel):
    order_id: UUID
    order_number: str
    status: str
    payment_status: str
    currency: str
    subtotal: Decimal = Field(decimal_places=2)
    discount_total: Decimal = Field(decimal_places=2)
    shipping_total: Decimal = Field(decimal_places=2)
    tax_total: Decimal = Field(decimal_places=2)
    grand_total: Decimal = Field(decimal_places=2)
    items: list[CheckoutItemResponse]

class CheckoutPreviewResponse(BaseModel):
    currency: str
    subtotal: Decimal = Field(decimal_places=2)
    discount_total: Decimal = Field(decimal_places=2)
    shipping_total: Decimal = Field(decimal_places=2)
    tax_total: Decimal = Field(decimal_places=2)
    grand_total: Decimal = Field(decimal_places=2)
    items: list[CheckoutItemResponse]


class StripeCheckoutSessionRequest(BaseModel):
    order_id: UUID


class StripeCheckoutSessionResponse(BaseModel):
    checkout_url: str
    stripe_checkout_session_id: str
