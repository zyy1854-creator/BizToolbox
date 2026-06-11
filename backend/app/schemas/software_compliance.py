from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Literal


OpenSourceType = Literal["yes", "no", "unknown"]


# ===== 软件合规清单 =====
class SoftwareComplianceOut(BaseModel):
    id: int
    name: str
    version: str | None
    publisher: str | None
    is_open_source: OpenSourceType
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
    name: str = Field(..., max_length=100)
    version: str | None = Field(None, max_length=50)
    publisher: str | None = Field(None, max_length=100)
    is_open_source: OpenSourceType = "unknown"
    country: str | None = Field(None, max_length=50)
    usage: str | None = Field(None, max_length=500)
    usage_type: str | None = Field(None, max_length=50)
    category: str | None = Field(None, max_length=50)
    alternatives: str | None = Field(None, max_length=200)
    remarks: str | None = Field(None, max_length=500)


class SoftwareComplianceUpdate(BaseModel):
    name: str | None = Field(None, max_length=100)
    version: str | None = Field(None, max_length=50)
    publisher: str | None = Field(None, max_length=100)
    is_open_source: OpenSourceType | None = None
    country: str | None = Field(None, max_length=50)
    usage: str | None = Field(None, max_length=500)
    usage_type: str | None = Field(None, max_length=50)
    category: str | None = Field(None, max_length=50)
    alternatives: str | None = Field(None, max_length=200)
    remarks: str | None = Field(None, max_length=500)


# ===== 软件合规申请 =====
class ApplicationCreate(BaseModel):
    software_name: str = Field(..., max_length=100)
    version: str | None = Field(None, max_length=50)
    publisher: str | None = Field(None, max_length=100)
    is_open_source: OpenSourceType = "unknown"
    country: str | None = Field(None, max_length=50)
    usage: str | None = Field(None, max_length=500)
    usage_type: str | None = Field(None, max_length=50)
    category: str | None = Field(None, max_length=50)
    alternatives: str | None = Field(None, max_length=200)
    remarks: str | None = Field(None, max_length=500)
    reason: str | None = Field(None, max_length=500)


class ApplicationOut(BaseModel):
    id: int
    user_id: int
    software_name: str
    version: str | None
    publisher: str | None
    is_open_source: OpenSourceType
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


# ===== 导入结果 =====
class ImportResult(BaseModel):
    success: int
    failed: int
    errors: list[str]
    total: int
