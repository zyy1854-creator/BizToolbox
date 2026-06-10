from pydantic import BaseModel, Field
from datetime import datetime


class SharedToolCreate(BaseModel):
    name: str = Field(..., max_length=100)
    description: str | None = Field(None, max_length=500)
    category: str = Field(..., max_length=50)
    os_type: str | None = Field(None, max_length=20)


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
    reason: str = Field(..., max_length=200)
