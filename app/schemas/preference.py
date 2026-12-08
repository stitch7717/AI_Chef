"""用户偏好记忆的数据契约。"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

PreferenceKind = Literal["ingredient", "taste", "avoid"]


class PreferenceIn(BaseModel):
    kind: PreferenceKind = Field(description="ingredient 常备食材 / taste 口味 / avoid 忌口")
    value: str = Field(min_length=1, max_length=50)
    source: Literal["manual", "auto"] = "manual"


class PreferenceUpdate(BaseModel):
    value: str = Field(min_length=1, max_length=50)


class PreferenceOut(BaseModel):
    id: int
    kind: str
    value: str
    source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
