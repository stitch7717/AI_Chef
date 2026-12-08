"""埋点事件的数据访问层。"""

from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event


async def bulk_insert(db: AsyncSession, events: list[Event]) -> int:
    """批量追加事件（只插入，不更新）。"""
    db.add_all(events)
    await db.commit()
    return len(events)


async def count_by_name(db: AsyncSession, name: str, since: datetime) -> int:
    result = await db.execute(
        select(func.count()).select_from(Event)
        .where(Event.event_name == name, Event.created_at >= since)
    )
    return int(result.scalar_one())


async def count_distinct_users(db: AsyncSession, name: str, start: datetime, end: datetime) -> int:
    """区间内触发某事件的去重用户数（未登录事件不计入）。"""
    result = await db.execute(
        select(func.count(func.distinct(Event.user_id)))
        .where(
            Event.event_name == name,
            Event.user_id.is_not(None),
            Event.created_at >= start,
            Event.created_at < end,
        )
    )
    return int(result.scalar_one())


async def list_events(db: AsyncSession, name: str | None, since: datetime, limit: int = 500):
    stmt = select(Event).where(Event.created_at >= since)
    if name:
        stmt = stmt.where(Event.event_name == name)
    stmt = stmt.order_by(Event.id.desc()).limit(limit)
    result = await db.execute(stmt)
    return result.scalars().all()


async def search_result_stats(db: AsyncSession, since: datetime) -> dict:
    """命中率原始数据：按 props 里的 source 统计检索结果分布。

    props 是 JSON 字符串，这里用 SQL 侧的字符串匹配做粗分桶，
    避免为埋点再引入 JSONB 迁移；精确口径由服务层解析 props 后计算。
    """
    result = await db.execute(
        select(Event.props).where(
            Event.event_name == "search_result", Event.created_at >= since
        )
    )
    rows = result.scalars().all()
    return {"rows": rows}


def day_range(days: int) -> tuple[datetime, datetime]:
    """返回 [今天-days, 今天) 的 UTC 区间。"""
    now = datetime.utcnow()
    today = datetime(now.year, now.month, now.day)
    return today - timedelta(days=days), today
