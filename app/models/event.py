"""
埋点事件模型（app/models/event.py）

产品侧四项核心指标的原始数据来源：
- 入口选择率：entry_selected
- 命中率：search_result（props.hit / props.source）
- 浏览深度：recipe_view
- 次日复用率：session_start（按用户 + 自然日去重）

事件由前端批量上报，只做追加写入，不做更新（埋点数据不可变）。
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin


class Event(Base, IdMixin):
    __tablename__ = "events"

    # 未登录也允许上报（落地页行为），因此 user_id 可空
    user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    session_id: Mapped[int | None] = mapped_column(BigInteger, index=True)

    # 事件名：entry_selected / search_result / recipe_view / session_start / app_open
    event_name: Mapped[str] = mapped_column(String(50), index=True)

    # 页面标识：chat / pantry / recipes / preferences
    page: Mapped[str | None] = mapped_column(String(50))

    # 事件属性，JSON 字符串（避免引入 JSONB 类型迁移成本，查询用 ->> 之外的方式由服务层解析）
    props: Mapped[str | None] = mapped_column(Text)

    # 客户端事件发生时间（用于「次日复用」这类跨零点口径，服务器时间只做兜底）
    client_ts: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    __table_args__ = (
        Index("idx_events_name_time", "event_name", "created_at"),
        Index("idx_events_user_time", "user_id", "created_at"),
    )
