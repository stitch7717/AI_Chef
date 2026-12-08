"""
埋点上下文与事件写入（app/core/tracking.py）

两个用途：
1) 请求级上下文：用 contextvars 携带 user_id / session_id，供 Agent 工具内部上报事件
   （工具函数拿不到 FastAPI 的依赖注入，只能靠上下文传递）；
2) 服务端事件写入：本地检索命中/未命中这类只有服务端才知道的事件，由这里落库。

埋点失败绝不能影响主链路：所有写入都吞异常并只打日志。
"""

import json
import logging
from contextvars import ContextVar
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# 请求级埋点上下文：{"user_id": int|None, "session_id": int|None}
track_ctx: ContextVar[dict] = ContextVar("track_ctx", default={"user_id": None, "session_id": None})


def set_track_context(user_id: int | None, session_id: int | None):
    """在请求入口设置上下文，返回 token 用于 reset。"""
    return track_ctx.set({"user_id": user_id, "session_id": session_id})


def reset_track_context(token) -> None:
    try:
        track_ctx.reset(token)
    except ValueError:
        pass


async def record_event(
    event_name: str,
    props: dict | None = None,
    page: str | None = None,
    user_id: int | None = None,
    session_id: int | None = None,
) -> None:
    """服务端写入一条埋点事件（失败不影响主链路）。"""
    ctx = track_ctx.get()
    try:
        from app.core.db import async_session_factory
        from app.models.event import Event

        row = Event(
            user_id=user_id if user_id is not None else ctx.get("user_id"),
            session_id=session_id if session_id is not None else ctx.get("session_id"),
            event_name=event_name,
            page=page,
            props=json.dumps(props, ensure_ascii=False) if props else None,
            client_ts=datetime.now(timezone.utc),
        )
        async with async_session_factory() as db:
            db.add(row)
            await db.commit()
    except Exception as exc:  # noqa: BLE001 - 埋点不允许影响业务
        logger.warning("埋点写入失败 event=%s: %s", event_name, exc)
