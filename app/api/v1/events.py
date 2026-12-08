"""
埋点路由（app/api/v1/events.py）

- POST /events：前端批量上报事件（允许未登录，用于落地页与登录前行为）
- GET  /events/metrics：按四项核心指标聚合，供产品复盘使用
"""

import json
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import bearer_scheme, get_current_user
from app.core.db import get_db
from app.core.security import decode_token
from app.models.event import Event
from app.models.user import User
from app.repositories import event as event_repo
from app.schemas.event import EventBatchIn

router = APIRouter(prefix="/events", tags=["埋点"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def report_events(
    batch: EventBatchIn,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    """批量上报事件。

    未登录也允许上报（user_id 记为 NULL），登录后的事件带上 user_id，
    这样「次日复用率」这类需要用户维度的指标才可计算。
    """
    user_id = None
    if credentials:
        try:
            user_id = decode_token(credentials.credentials)
        except Exception:
            user_id = None  # token 过期或无效时按匿名上报，不阻断前端

    rows = [
        Event(
            user_id=user_id,
            session_id=e.session_id,
            event_name=e.event_name,
            page=e.page,
            props=json.dumps(e.props, ensure_ascii=False) if e.props else None,
            client_ts=e.client_ts,
        )
        for e in batch.events
    ]
    accepted = await event_repo.bulk_insert(db, rows)
    return {"accepted": accepted}


@router.get("/metrics")
async def metrics(
    days: int = Query(7, ge=1, le=90, description="统计窗口（天）"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """四项核心指标聚合。

    口径见 docs/埋点与指标方案.md：
    - 入口选择率：使用「拍照/描述食材」入口的会话占比
    - 命中率：本地菜谱库命中（未触发联网搜索）的检索占比
    - 浏览深度：平均每次会话查看的菜谱数
    - 次日复用率：当日活跃用户中次日再次活跃的比例
    """
    start, end = event_repo.day_range(days)
    since = start

    # ---- 入口选择率 ----
    entries = await event_repo.list_events(db, "entry_selected", since, limit=5000)
    entry_total = len(entries)
    ingredient_entry = 0
    for e in entries:
        props = _props(e)
        if props.get("entry") in ("photo", "text"):
            ingredient_entry += 1

    # ---- 命中率 ----
    searches = await event_repo.list_events(db, "search_result", since, limit=5000)
    search_total = len(searches)
    local_hit = 0
    for e in searches:
        props = _props(e)
        if props.get("hit") is True or props.get("source") == "local":
            local_hit += 1

    # ---- 浏览深度 ----
    views = await event_repo.list_events(db, "recipe_view", since, limit=10000)
    view_total = len(views)
    view_sessions = {e.session_id for e in views if e.session_id is not None}

    # ---- 次日复用率（按自然日 + 用户去重） ----
    starts = await event_repo.list_events(db, "session_start", since, limit=10000)
    active_by_day: dict[str, set[int]] = defaultdict(set)
    for e in starts:
        if e.user_id is None:
            continue
        day = (e.client_ts or e.created_at).date().isoformat()
        active_by_day[day].add(e.user_id)

    reused, base = 0, 0
    for day, users in active_by_day.items():
        next_day = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
        nxt = active_by_day.get(next_day)
        if nxt is None:
            continue
        base += len(users)
        reused += len(users & nxt)

    return {
        "window_days": days,
        "since": start.isoformat(),
        "entry_choice_rate": _rate(ingredient_entry, entry_total),
        "hit_rate": _rate(local_hit, search_total),
        "browse_depth": round(view_total / len(view_sessions), 2) if view_sessions else 0.0,
        "next_day_retention": _rate(reused, base),
        "raw": {
            "entry_events": entry_total,
            "ingredient_entry_events": ingredient_entry,
            "search_events": search_total,
            "local_hit_events": local_hit,
            "recipe_view_events": view_total,
            "view_sessions": len(view_sessions),
            "retention_base_users": base,
            "retention_reused_users": reused,
        },
    }


def _props(e: Event) -> dict:
    if not e.props:
        return {}
    try:
        return json.loads(e.props)
    except (TypeError, ValueError):
        return {}


def _rate(numerator: int, denominator: int) -> float:
    if not denominator:
        return 0.0
    return round(numerator / denominator, 4)


@router.get("/recent")
async def recent_events(
    name: str | None = None,
    days: int = Query(1, ge=1, le=30),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """最近事件明细，便于核对埋点是否正确上报。"""
    start, _ = event_repo.day_range(days)
    rows = await event_repo.list_events(db, name, start, limit=200)
    return [
        {
            "id": r.id,
            "event_name": r.event_name,
            "page": r.page,
            "props": _props(r),
            "user_id": r.user_id,
            "session_id": r.session_id,
            "created_at": r.created_at,
        }
        for r in rows
    ]
