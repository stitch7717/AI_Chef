"""用户偏好记忆的数据访问层。"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.preference import UserPreference

KINDS = ("ingredient", "taste", "avoid")


async def list_by_user(db: AsyncSession, user_id: int, kind: str | None = None):
    stmt = select(UserPreference).where(UserPreference.user_id == user_id)
    if kind:
        stmt = stmt.where(UserPreference.kind == kind)
    stmt = stmt.order_by(UserPreference.kind, UserPreference.id)
    result = await db.execute(stmt)
    return result.scalars().all()


async def get_by_id(db: AsyncSession, user_id: int, pref_id: int) -> UserPreference | None:
    result = await db.execute(
        select(UserPreference).where(
            UserPreference.id == pref_id, UserPreference.user_id == user_id
        )
    )
    return result.scalar_one_or_none()


async def add(db: AsyncSession, pref: UserPreference) -> UserPreference:
    """新增偏好；同一用户同类别同值重复添加时返回已有记录（幂等）。"""
    existing = await db.execute(
        select(UserPreference).where(
            UserPreference.user_id == pref.user_id,
            UserPreference.kind == pref.kind,
            UserPreference.value == pref.value,
        )
    )
    found = existing.scalar_one_or_none()
    if found:
        return found
    db.add(pref)
    try:
        await db.commit()
    except IntegrityError:
        # 并发下唯一索引冲突：回滚后返回已存在的那条
        await db.rollback()
        existing = await db.execute(
            select(UserPreference).where(
                UserPreference.user_id == pref.user_id,
                UserPreference.kind == pref.kind,
                UserPreference.value == pref.value,
            )
        )
        return existing.scalar_one()
    await db.refresh(pref)
    return pref


async def update_value(db: AsyncSession, pref: UserPreference, value: str) -> UserPreference:
    pref.value = value
    await db.commit()
    await db.refresh(pref)
    return pref


async def remove(db: AsyncSession, pref: UserPreference) -> None:
    await db.delete(pref)
    await db.commit()
