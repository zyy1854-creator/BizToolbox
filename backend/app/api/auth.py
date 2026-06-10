from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, field_validator
import re
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import asyncio
import logging
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut
from app.services.auth import authenticate_dingtalk_user
from app.services.dingtalk import get_auth_url, verify_state
from app.utils.dependencies import get_current_user
from app.utils.security import verify_password, create_access_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# 登录速率限制
_login_attempts: dict[str, list[datetime]] = defaultdict(list)
_login_lock = asyncio.Lock()

MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_MINUTES = 5
MAX_TRACKED_IPS = 10000  # 防止字典无限增长


async def check_login_rate_limit(ip: str) -> bool:
    """检查登录速率，返回 True 表示允许登录"""
    async with _login_lock:
        now = datetime.now()
        cutoff = now - timedelta(minutes=LOGIN_WINDOW_MINUTES)

        # 清理过期记录
        _login_attempts[ip] = [t for t in _login_attempts[ip] if t > cutoff]

        # 防止字典无限增长：超过阈值时清理最旧的 IP 条目
        if len(_login_attempts) > MAX_TRACKED_IPS:
            # 清理所有空列表或过期的 IP 条目
            ips_to_remove = [
                k for k, v in _login_attempts.items()
                if not v or all(t <= cutoff for t in v)
            ]
            for ip_to_remove in ips_to_remove:
                del _login_attempts[ip_to_remove]

        if len(_login_attempts[ip]) >= MAX_LOGIN_ATTEMPTS:
            return False

        _login_attempts[ip].append(now)
        return True


class LoginRequest(BaseModel):
    username: str
    password: str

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
        if len(v) > 128:
            raise ValueError('密码长度不能超过128个字符')
        return v


@router.post("/login")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    # 获取客户端真实 IP（支持反向代理）
    # 注意：需在 Nginx 中配置 proxy_set_header X-Real-IP $remote_addr;
    # 或 proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    client_ip = (
        request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        or request.headers.get("x-real-ip", "")
        or (request.client.host if request.client else "unknown")
    )

    # 检查登录速率限制
    if not await check_login_rate_limit(client_ip):
        raise HTTPException(
            status_code=429,
            detail=f"登录尝试次数过多，请 {LOGIN_WINDOW_MINUTES} 分钟后再试"
        )

    result = await db.execute(select(User).where(User.username == body.username))
    user = result.scalar_one_or_none()
    if user is None or not user.hashed_password:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 检查用户是否已停用
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被停用，请联系管理员")

    # 更新最后登录时间
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()

    token = create_access_token({"sub": str(user.id)})
    return {
        "token": token,
        "user": UserOut.model_validate(user).model_dump(),
    }


@router.get("/dingtalk")
async def dingtalk_login():
    auth_url, state = get_auth_url()
    return {"auth_url": auth_url, "state": state}


@router.get("/callback")
async def dingtalk_callback(code: str, state: str, db: AsyncSession = Depends(get_db)):
    # 验证 state 参数防止 CSRF 攻击
    if not verify_state(state):
        logger.warning(f"Invalid OAuth state: {state}")
        raise HTTPException(status_code=400, detail="授权验证失败，请重新登录")

    try:
        user, token = await authenticate_dingtalk_user(db, code)
        return {
            "token": token,
            "user": UserOut.model_validate(user).model_dump(),
        }
    except Exception as e:
        logger.error("DingTalk login failed: %s", e, exc_info=True)
        raise HTTPException(status_code=400, detail="钉钉登录失败，请重试")


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    """注销当前会话。注意：JWT令牌在到期前仍然有效，客户端应清除本地令牌。"""
    return {"message": "已登出，请清除本地令牌"}
