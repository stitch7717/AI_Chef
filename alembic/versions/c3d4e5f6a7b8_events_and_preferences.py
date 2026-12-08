"""events + user_preferences

Revision ID: c3d4e5f6a7b8
Revises: a1f2c3d4e5b6
Create Date: 2026-12-07

业务背景：
1) 埋点：产品侧四项核心指标（入口选择率 / 命中率 / 浏览深度 / 次日复用率）需要原始事件数据；
2) 偏好记忆：把「系统记住了什么」变成用户可见、可改、可删的入口，而不是停留在对话上下文里。
"""

import sqlalchemy as sa
from alembic import op

revision = "c3d4e5f6a7b8"
down_revision = "a1f2c3d4e5b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("session_id", sa.BigInteger(), nullable=True),
        sa.Column("event_name", sa.String(length=50), nullable=False),
        sa.Column("page", sa.String(length=50), nullable=True),
        sa.Column("props", sa.Text(), nullable=True),
        sa.Column("client_ts", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_events_user_id", "events", ["user_id"])
    op.create_index("ix_events_session_id", "events", ["session_id"])
    op.create_index("ix_events_event_name", "events", ["event_name"])
    op.create_index("ix_events_created_at", "events", ["created_at"])
    op.create_index("idx_events_name_time", "events", ["event_name", "created_at"])
    op.create_index("idx_events_user_time", "events", ["user_id", "created_at"])

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("value", sa.String(length=50), nullable=False),
        sa.Column("source", sa.String(length=10), nullable=False, server_default="manual"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_user_preferences_user_id", "user_preferences", ["user_id"])
    op.create_index("ix_user_preferences_kind", "user_preferences", ["kind"])
    op.create_index(
        "uq_user_pref", "user_preferences", ["user_id", "kind", "value"], unique=True
    )


def downgrade() -> None:
    op.drop_index("uq_user_pref", table_name="user_preferences")
    op.drop_index("ix_user_preferences_kind", table_name="user_preferences")
    op.drop_index("ix_user_preferences_user_id", table_name="user_preferences")
    op.drop_table("user_preferences")

    op.drop_index("idx_events_user_time", table_name="events")
    op.drop_index("idx_events_name_time", table_name="events")
    op.drop_index("ix_events_created_at", table_name="events")
    op.drop_index("ix_events_event_name", table_name="events")
    op.drop_index("ix_events_session_id", table_name="events")
    op.drop_index("ix_events_user_id", table_name="events")
    op.drop_table("events")
