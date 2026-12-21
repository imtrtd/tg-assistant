"""add group moderation tables

Revision ID: 9a2c7f1e6b40
Revises: 8a7d2c4e9f10
Create Date: 2027-01-08 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "9a2c7f1e6b40"
down_revision: str | None = "8a7d2c4e9f10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "moderated_chats",
        sa.Column("chat_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("bot_status", sa.String(length=24), nullable=False),
        sa.Column("settings", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_update_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("chat_id", name=op.f("pk_moderated_chats")),
    )
    op.create_table(
        "group_messages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("message_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("first_name", sa.String(length=128), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("media_type", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("deleted", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["chat_id"], ["moderated_chats.chat_id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_group_messages")),
        sa.UniqueConstraint("chat_id", "message_id", name="uq_group_messages_chat_message"),
    )
    op.create_index(
        "ix_group_messages_chat_time", "group_messages", ["chat_id", "created_at"]
    )
    op.create_index("ix_group_messages_chat_user", "group_messages", ["chat_id", "user_id"])
    op.create_table(
        "group_members",
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("first_name", sa.String(length=128), nullable=True),
        sa.Column("username", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("joined_at", sa.DateTime(), nullable=False),
        sa.Column("warning_count", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["chat_id"], ["moderated_chats.chat_id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("chat_id", "user_id", name=op.f("pk_group_members")),
    )
    op.create_index("ix_group_members_chat_status", "group_members", ["chat_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_group_members_chat_status", table_name="group_members")
    op.drop_table("group_members")
    op.drop_index("ix_group_messages_chat_user", table_name="group_messages")
    op.drop_index("ix_group_messages_chat_time", table_name="group_messages")
    op.drop_table("group_messages")
    op.drop_table("moderated_chats")
