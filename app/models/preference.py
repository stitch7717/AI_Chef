"""
用户偏好记忆模型（app/models/preference.py）

对应产品侧「记忆可见入口」：用户可以按食材、口味、忌口三类查看、修改与删除
系统记住的偏好，而不是让记忆停留在对话上下文里变成黑盒。

- kind: ingredient（常备食材）/ taste（口味偏好）/ avoid（忌口）
- source: manual（用户手动添加）/ auto（从对话中自动抽取）
"""

from sqlalchemy import BigInteger, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, IdMixin, TimestampMixin


class UserPreference(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_preferences"

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    # ingredient / taste / avoid
    kind: Mapped[str] = mapped_column(String(20), index=True)

    # 偏好值：番茄 / 不吃辣 / 香菜
    value: Mapped[str] = mapped_column(String(50))

    # manual / auto
    source: Mapped[str] = mapped_column(String(10), default="manual")

    __table_args__ = (
        # 同一用户同类别同值只保留一条，重复添加幂等
        Index("uq_user_pref", "user_id", "kind", "value", unique=True),
    )
