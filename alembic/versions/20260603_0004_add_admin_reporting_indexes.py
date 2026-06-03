"""add admin reporting indexes

Revision ID: 20260603_0004
Revises: 20260603_0003
Create Date: 2026-06-03 00:00:00.000000
"""

from __future__ import annotations

from alembic import op


revision = "20260603_0004"
down_revision = "20260603_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_orders_status_created_at",
        "orders",
        ["payment_status", "order_status", "created_at"],
    )
    op.create_index("ix_orders_created_at", "orders", ["created_at"])
    op.create_index(
        "ix_products_active_stock",
        "products",
        ["is_active", "stock_quantity"],
    )
    op.create_index(
        "ix_inventory_movements_created_at",
        "inventory_movements",
        ["created_at"],
    )
    op.create_index(
        "ix_inventory_movements_movement_type",
        "inventory_movements",
        ["movement_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_inventory_movements_movement_type", table_name="inventory_movements")
    op.drop_index("ix_inventory_movements_created_at", table_name="inventory_movements")
    op.drop_index("ix_products_active_stock", table_name="products")
    op.drop_index("ix_orders_created_at", table_name="orders")
    op.drop_index("ix_orders_status_created_at", table_name="orders")
