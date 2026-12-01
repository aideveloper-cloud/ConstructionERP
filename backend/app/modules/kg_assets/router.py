"""K Garden company assets API (mounted at /api/v1/kg-assets)."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select

from app.dependencies import CurrentUserId, RequirePermission, SessionDep
from app.modules.kg_assets.models import KgAsset
from app.modules.kg_assets.schemas import KgAssetCreate, KgAssetResponse, KgAssetUpdate

router = APIRouter(tags=["kg_assets"])

PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_PHOTO_BYTES = 8 * 1024 * 1024


def photo_dir() -> Path:
    base = os.environ.get("OE_DATA_DIR") or os.environ.get("DATA_DIR") or str(Path.home() / ".openestimate")
    d = Path(base) / "kg_assets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _out(a: KgAsset) -> KgAssetResponse:
    r = KgAssetResponse.model_validate(a)
    r.has_photo = bool(a.photo)
    return r


async def _get(session, asset_id: uuid.UUID) -> KgAsset:
    a = await session.get(KgAsset, asset_id)
    if a is None:
        raise HTTPException(status_code=404, detail="ไม่พบรายการทรัพย์สินนี้")
    return a


@router.get("/", response_model=list[KgAssetResponse], dependencies=[Depends(RequirePermission("kg_assets.read"))])
async def list_assets(session: SessionDep, kind: str | None = Query(default=None)) -> list[KgAssetResponse]:
    q = select(KgAsset).order_by(KgAsset.kind, KgAsset.category, KgAsset.name)
    if kind:
        q = q.where(KgAsset.kind == kind)
    return [_out(a) for a in (await session.execute(q)).scalars()]


@router.get("/summary", dependencies=[Depends(RequirePermission("kg_assets.read"))])
async def summary(session: SessionDep) -> dict:
    """Counts per kind, category and check status (the page's summary cards)."""
    rows = (await session.execute(
        select(KgAsset.kind, KgAsset.category, KgAsset.check_status, func.count()).group_by(
            KgAsset.kind, KgAsset.category, KgAsset.check_status)
    )).all()
    out: dict = {}
    for kind, category, check, n in rows:
        k = out.setdefault(kind, {"total": 0, "by_category": {}, "by_check": {}})
        k["total"] += n
        k["by_category"][category or ""] = k["by_category"].get(category or "", 0) + n
        k["by_check"][check] = k["by_check"].get(check, 0) + n
    return out


@router.post("/", response_model=KgAssetResponse, status_code=201,
             dependencies=[Depends(RequirePermission("kg_assets.create"))])
async def create_asset(data: KgAssetCreate, session: SessionDep, user_id: CurrentUserId) -> KgAssetResponse:
    if data.source_ref:
        existing = (await session.execute(select(KgAsset).where(KgAsset.source_ref == data.source_ref))).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(status_code=409, detail=f"มีรายการนี้แล้ว ({data.source_ref})")
    a = KgAsset(**data.model_dump(), updated_by=str(user_id))
    session.add(a)
    await session.flush()
    await session.refresh(a)
    return _out(a)


@router.patch("/{asset_id}", response_model=KgAssetResponse, dependencies=[Depends(RequirePermission("kg_assets.update"))])
async def update_asset(asset_id: uuid.UUID, data: KgAssetUpdate, session: SessionDep, user_id: CurrentUserId) -> KgAssetResponse:
    a = await _get(session, asset_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(a, field, value)
    a.updated_by = str(user_id)
    await session.flush()
    await session.refresh(a)
    return _out(a)


@router.delete("/{asset_id}", status_code=204, dependencies=[Depends(RequirePermission("kg_assets.delete"))])
async def delete_asset(asset_id: uuid.UUID, session: SessionDep) -> Response:
    a = await _get(session, asset_id)
    if a.photo:
        (photo_dir() / a.photo).unlink(missing_ok=True)
    await session.delete(a)
    await session.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{asset_id}/photo", response_model=KgAssetResponse, dependencies=[Depends(RequirePermission("kg_assets.update"))])
async def put_photo(asset_id: uuid.UUID, session: SessionDep, user_id: CurrentUserId, file: UploadFile = File(...)) -> KgAssetResponse:
    a = await _get(session, asset_id)
    ext = PHOTO_TYPES.get((file.content_type or "").lower())
    if not ext:
        raise HTTPException(status_code=415, detail="รองรับเฉพาะรูป JPG, PNG หรือ WebP")
    data = await file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=413, detail="รูปใหญ่เกิน 8 MB")
    name = f"{a.id}-{uuid.uuid4().hex[:8]}{ext}"
    (photo_dir() / name).write_bytes(data)
    if a.photo:
        (photo_dir() / a.photo).unlink(missing_ok=True)
    a.photo = name
    a.updated_by = str(user_id)
    await session.flush()
    await session.refresh(a)
    return _out(a)


@router.get("/{asset_id}/photo", dependencies=[Depends(RequirePermission("kg_assets.read"))])
async def get_photo(asset_id: uuid.UUID, session: SessionDep) -> FileResponse:
    a = await _get(session, asset_id)
    path = photo_dir() / (a.photo or "")
    if not a.photo or not path.is_file():
        raise HTTPException(status_code=404, detail="ยังไม่มีรูป")
    return FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})
