"""
偏好记忆路由（app/api/v1/preferences.py）

对应产品侧「记忆可见入口」：用户可按食材 / 口味 / 忌口查看、修改与删除系统记住的偏好。
所有接口都按当前登录用户隔离，越权访问一律 404（与库存、收藏一致）。
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models.preference import UserPreference
from app.models.user import User
from app.repositories import preference as pref_repo
from app.schemas.preference import PreferenceIn, PreferenceOut, PreferenceUpdate

router = APIRouter(prefix="/preferences", tags=["偏好记忆"])


@router.get("", response_model=list[PreferenceOut])
async def list_preferences(
    kind: str | None = Query(None, description="ingredient / taste / avoid，留空返回全部"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """我的偏好记忆（按类别分组由前端展示）。"""
    if kind is not None and kind not in pref_repo.KINDS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="kind 只能是 ingredient / taste / avoid")
    rows = await pref_repo.list_by_user(db, user.id, kind)
    return [PreferenceOut.model_validate(r) for r in rows]


@router.post("", response_model=PreferenceOut, status_code=201)
async def add_preference(
    body: PreferenceIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """新增一条偏好（重复添加幂等，返回已有记录）。"""
    pref = UserPreference(
        user_id=user.id, kind=body.kind, value=body.value.strip(), source=body.source
    )
    saved = await pref_repo.add(db, pref)
    return PreferenceOut.model_validate(saved)


@router.patch("/{pref_id}", response_model=PreferenceOut)
async def update_preference(
    pref_id: int,
    body: PreferenceUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """修改偏好值（只能改自己的）。"""
    pref = await pref_repo.get_by_id(db, user.id, pref_id)
    if pref is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="偏好不存在")
    updated = await pref_repo.update_value(db, pref, body.value.strip())
    return PreferenceOut.model_validate(updated)


@router.delete("/{pref_id}", status_code=204)
async def delete_preference(
    pref_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除偏好（只能删自己的；不存在时也返回 204，幂等）。"""
    pref = await pref_repo.get_by_id(db, user.id, pref_id)
    if pref is not None:
        await pref_repo.remove(db, pref)
