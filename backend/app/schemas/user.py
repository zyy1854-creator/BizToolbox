from pydantic import BaseModel, field_validator
from datetime import datetime
import re


class UserOut(BaseModel):
    id: int
    dingtalk_id: str | None
    username: str
    email: str | None
    avatar: str | None
    is_admin: bool
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserListOut(BaseModel):
    """用户列表响应（分页）"""
    items: list[UserOut]
    total: int
    skip: int
    limit: int

    model_config = {"from_attributes": True}


class UserAdminUpdate(BaseModel):
    is_admin: bool


class UserActiveUpdate(BaseModel):
    is_active: bool


class UserCreate(BaseModel):
    username: str
    password: str
    email: str | None = None
    is_admin: bool = False

    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if not v or len(v) < 3 or len(v) > 32:
            raise ValueError('用户名长度需要3-32个字符')
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v or len(v) < 8:
            raise ValueError('密码长度至少8个字符')
        if len(v) > 64:
            raise ValueError('密码长度不能超过64个字符')
        if not re.search(r'[A-Za-z]', v):
            raise ValueError('密码必须包含至少一个字母')
        if not re.search(r'\d', v):
            raise ValueError('密码必须包含至少一个数字')
        return v

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v and not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', v):
            raise ValueError('邮箱格式无效')
        return v
