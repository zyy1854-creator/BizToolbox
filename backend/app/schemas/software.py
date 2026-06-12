from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class SoftwareVersionBase(BaseModel):
    platform: str
    link_type: str
    download_url: str | None = None


class PlatformConfig(BaseModel):
    """用于验证前端传来的 platforms JSON 数据"""
    id: int | None = None
    platform: str
    link_type: str
    download_url: str | None = None
    delete: bool = False
    has_new_file: bool = False  # 标记是否有新文件上传

    @field_validator('platform')
    @classmethod
    def validate_platform(cls, v: str) -> str:
        allowed = {'Windows', 'Mac', 'Linux', 'Android'}
        if v not in allowed:
            raise ValueError(f'平台必须是 {allowed} 之一')
        return v

    @field_validator('link_type')
    @classmethod
    def validate_link_type(cls, v: str) -> str:
        allowed = {'internal', 'external'}
        if v not in allowed:
            raise ValueError(f'链接类型必须是 {allowed} 之一')
        return v


class SoftwareVersionCreate(SoftwareVersionBase):
    pass


class SoftwareVersionOut(BaseModel):
    id: int
    platform: str
    link_type: str
    download_url: str | None
    file_name: str | None = None
    file_size: int | None
    download_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SoftwareCreate(BaseModel):
    name: str = Field(..., max_length=100)
    version: str | None = Field(None, max_length=50)
    description: str | None = Field(None, max_length=500)
    category: str = Field(..., max_length=50)
    os_type: str | None = Field(None, max_length=50)
    link_type: str = Field(..., pattern=r'^(internal|external)$')
    download_url: str | None = Field(None, max_length=500)


class SoftwareUpdate(BaseModel):
    name: str | None = Field(None, max_length=100)
    version: str | None = Field(None, max_length=50)
    description: str | None = Field(None, max_length=500)
    category: str | None = Field(None, max_length=50)
    os_type: str | None = Field(None, max_length=50)
    link_type: str | None = Field(None, pattern=r'^(internal|external)$')
    download_url: str | None = Field(None, max_length=500)


class SoftwareOut(BaseModel):
    id: int
    name: str
    version: str | None
    description: str | None
    category: str
    os_type: str | None
    link_type: str
    download_url: str | None
    file_size: int | None
    download_count: int
    versions: list[SoftwareVersionOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
