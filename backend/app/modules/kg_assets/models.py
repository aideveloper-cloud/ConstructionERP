"""K Garden company assets ORM model: one row per phone line, vehicle or item."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import JSON, Boolean, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

KINDS = ("phone", "vehicle", "item")
CHECK_STATUSES = ("not_checked", "checked_complete", "checked_incomplete")


class KgAsset(Base):
    """``kind`` phone: name = holder, category = department, code = number, attributes network/monthly_fee.
    ``kind`` vehicle: name = make/model, category = vehicle type, code = plate, attributes color/chassis_no/
    user/spare_key/fleet_card/gps. ``kind`` item: name, category tool|consumable, quantity, check_status."""

    __tablename__ = "oe_kg_asset"
    __table_args__ = (Index("ix_kg_asset_kind_category", "kind", "category"),)

    kind: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    code: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    check_status: Mapped[str] = mapped_column(String(30), nullable=False, default="not_checked")
    recheck: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    attributes: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    photo: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # where the row came from (e.g. "thaieurosteel:item:<photo id>"): imports never make it twice
    source_ref: Mapped[str | None] = mapped_column(String(200), nullable=True, unique=True)
    updated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
