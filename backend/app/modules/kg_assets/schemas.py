"""K Garden company assets: request and response shapes."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["phone", "vehicle", "item"]
CheckStatus = Literal["not_checked", "checked_complete", "checked_incomplete"]


class KgAssetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: Kind
    name: str = Field(..., min_length=1, max_length=500)
    category: str | None = Field(default=None, max_length=100)
    code: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    quantity: Decimal | None = Field(default=None, ge=0)
    check_status: CheckStatus = "not_checked"
    recheck: bool = False
    note: str | None = Field(default=None, max_length=2000)
    attributes: dict[str, Any] = Field(default_factory=dict)
    source_ref: str | None = Field(default=None, max_length=200)


class KgAssetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=500)
    category: str | None = Field(default=None, max_length=100)
    code: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    quantity: Decimal | None = Field(default=None, ge=0)
    check_status: CheckStatus | None = None
    recheck: bool | None = None
    note: str | None = Field(default=None, max_length=2000)
    attributes: dict[str, Any] | None = None


class KgAssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    name: str
    category: str | None = None
    code: str | None = None
    description: str | None = None
    quantity: Decimal | None = None
    check_status: str
    recheck: bool
    note: str | None = None
    attributes: dict[str, Any] = {}
    has_photo: bool = False
    source_ref: str | None = None
    created_at: datetime
    updated_at: datetime
