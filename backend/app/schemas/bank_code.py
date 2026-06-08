from pydantic import BaseModel, field_validator
from datetime import datetime


class BankCodeBase(BaseModel):
    """联行号基础字段"""
    bank_code: str
    bank_name: str
    bank_code_short: str | None = None
    province: str
    city: str
    county: str | None = None
    branch_name: str
    region_code: str | None = None

    @field_validator('bank_code')
    @classmethod
    def validate_bank_code(cls, v: str) -> str:
        if not v or len(v) != 12 or not v.isdigit():
            raise ValueError('联行号必须为12位数字')
        return v


class BankCodeCreate(BankCodeBase):
    """创建联行号"""
    pass


class BankCodeUpdate(BaseModel):
    """更新联行号（所有字段可选）"""
    bank_code: str | None = None
    bank_name: str | None = None
    bank_code_short: str | None = None
    province: str | None = None
    city: str | None = None
    county: str | None = None
    branch_name: str | None = None
    region_code: str | None = None


class BankCodeOut(BankCodeBase):
    """联行号输出"""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BankCodeListOut(BaseModel):
    """分页列表输出"""
    items: list[BankCodeOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ImportResult(BaseModel):
    """导入结果"""
    success: int
    failed: int
    errors: list[str] = []
    total: int
