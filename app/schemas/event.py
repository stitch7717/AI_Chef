"""埋点事件的数据契约。"""

from datetime import datetime

from pydantic import BaseModel, Field


class EventIn(BaseModel):
    event_name: str = Field(max_length=50, description="事件名，如 entry_selected / search_result")
    page: str | None = Field(default=None, max_length=50)
    props: dict | None = Field(default=None, description="事件属性，任意 JSON 对象")
    session_id: int | None = None
    client_ts: datetime | None = None


class EventBatchIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=50, description="单次最多上报 50 条")


class EventOut(BaseModel):
    id: int
    event_name: str
    page: str | None
    props: dict | None
    client_ts: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
