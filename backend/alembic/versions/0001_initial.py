"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("role", sa.String(20), nullable=False, server_default="walker"),
        sa.Column("phone", sa.String(32)),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "walkers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("display_name", sa.String(80), nullable=False),
        sa.Column("color", sa.String(16), nullable=False, server_default="#0ea5e9"),
        sa.Column("weekly_schedule", sa.JSON, nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("zones", sa.JSON, nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("daily_capacity", sa.Integer, nullable=False, server_default="8"),
        sa.Column("hourly_rate", sa.Numeric(8, 2), nullable=False, server_default="30.00"),
        sa.Column("rating", sa.Numeric(3, 2), nullable=False, server_default="5.00"),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, index=True),
        sa.Column("phone", sa.String(32)),
        sa.Column("email", sa.String(255)),
        sa.Column("address", sa.String(255)),
        sa.Column("apt", sa.String(32)),
        sa.Column("zone", sa.String(80)),
        sa.Column("notes", sa.Text),
        sa.Column("stripe_customer_id", sa.String(64)),
        sa.Column("payment_method_default", sa.String(16), nullable=False, server_default="card"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "dogs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("customer_id", sa.Integer, sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(80), nullable=False, index=True),
        sa.Column("breed", sa.String(80)),
        sa.Column("age", sa.Integer),
        sa.Column("notes", sa.Text),
        sa.Column("photo_url", sa.String(512)),
        sa.Column("behavior_flags", sa.JSON, nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "walks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("customer_id", sa.Integer, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("dog_id", sa.Integer, sa.ForeignKey("dogs.id"), nullable=False),
        sa.Column("walker_id", sa.Integer, sa.ForeignKey("walkers.id")),
        sa.Column("scheduled_start", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("duration_min", sa.Integer, nullable=False, server_default="30"),
        sa.Column("service_type", sa.String(20), nullable=False, server_default="walk"),
        sa.Column("status", sa.String(20), nullable=False, server_default="scheduled", index=True),
        sa.Column("price", sa.Numeric(8, 2), nullable=False, server_default="0"),
        sa.Column("payment_method", sa.String(16), nullable=False, server_default="card"),
        sa.Column("payment_status", sa.String(16), nullable=False, server_default="unpaid"),
        sa.Column("notes", sa.Text),
        sa.Column("walker_notes", sa.Text),
        sa.Column("ai_summary", sa.Text),
        sa.Column("photo_urls", sa.JSON, nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("route_order", sa.Integer),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("google_calendar_event_id", sa.String(128), index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "recurring_walks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("customer_id", sa.Integer, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("dog_id", sa.Integer, sa.ForeignKey("dogs.id"), nullable=False),
        sa.Column("walker_id", sa.Integer, sa.ForeignKey("walkers.id")),
        sa.Column("weekday_pattern", sa.JSON, nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("time_of_day", sa.String(8), nullable=False, server_default="10:00"),
        sa.Column("duration_min", sa.Integer, nullable=False, server_default="30"),
        sa.Column("price", sa.Numeric(8, 2), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "payments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("walk_id", sa.Integer, sa.ForeignKey("walks.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("method", sa.String(16), nullable=False),
        sa.Column("amount", sa.Numeric(8, 2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="unpaid"),
        sa.Column("stripe_payment_link", sa.String(512)),
        sa.Column("stripe_session_id", sa.String(128)),
        sa.Column("cash_received_photo_url", sa.String(512)),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("recipient_type", sa.String(16), nullable=False),
        sa.Column("recipient_id", sa.Integer),
        sa.Column("channel", sa.String(16), nullable=False, server_default="sms"),
        sa.Column("template", sa.String(64), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column("error", sa.Text),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("entity_type", sa.String(32), nullable=False, index=True),
        sa.Column("entity_id", sa.Integer, nullable=False, index=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("actor_id", sa.Integer),
        sa.Column("reason", sa.Text),
        sa.Column("payload", sa.JSON, nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("ts", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("notifications")
    op.drop_table("payments")
    op.drop_table("recurring_walks")
    op.drop_table("walks")
    op.drop_table("dogs")
    op.drop_table("customers")
    op.drop_table("walkers")
    op.drop_table("users")
