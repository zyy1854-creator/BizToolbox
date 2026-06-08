from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Literal


# ===== 软件合规清单 =====
class SoftwareComplianceOut(BaseModel):
    id: int
    name: str
    version: str | None
    publisher: str | None
    is_open_source: bool
    country: str | None
    usage: str | None
    usage_type: str | None
    category: str | None
    alternatives: str | None
    remarks: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SoftwareComplianceCreate(BaseModel):
    name: str
    version: str | None = None
    publisher: str | None = None
    is_open_source: bool = False
    country: str | None = None
    usage: str | None = None
    usage_type: str | None = None
    category: str | None = None
    alternatives: str | None = None
    remarks: str | None = None


class SoftwareComplianceUpdate(BaseModel):
    name: str | None = None
    version: str | None = None
    publisher: str | None = None
    is_open_source: bool | None = None
    country: str | None = None
    usage: str | None = None
    usage_type: str | None = None
    category: str | None = None
    alternatives: str | None = None
    remarks: str | None = None


# ===== 软件合规申请 =====
class ApplicationCreate(BaseModel):
    software_name: str
    version: str | None = None
    publisher: str | None = None
    is_open_source: bool = False
    country: str | None = None
    usage: str | None = None
    usage_type: str | None = None
    category: str | None = None
    alternatives: str | None = None
    remarks: str | None = None
    reason: str | None = None


class ApplicationOut(BaseModel):
    id: int
    user_id: int
    software_name: str
    version: str | None
    publisher: str | None
    is_open_source: bool
    country: str | None
    usage: str | None
    usage_type: str | None
    category: str | None
    alternatives: str | None
    remarks: str | None
    reason: str | None
    status: str
    review_comment: str | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationReview(BaseModel):
    status: Literal["approved", "rejected"]
    review_comment: str | None = None
