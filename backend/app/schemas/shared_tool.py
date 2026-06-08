from pydantic import BaseModel
from datetime import datetime


class SharedToolCreate(BaseModel):
    name: str
    description: str | None = None
    category: str
    os_type: str | None = None


class SharedToolOut(BaseModel):
    id: int
    name: str
    description: str | None
    category: str
    os_type: str | None
    file_name: str
    file_size: int
    status: str
    reject_reason: str | None
    uploaded_by: int
    created_at: datetime
    reviewed_by: int | None
    reviewed_at: datetime | None

    model_config = {"from_attributes": True}


class SharedToolApprove(BaseModel):
    pass


class SharedToolReject(BaseModel):
    reason: str
