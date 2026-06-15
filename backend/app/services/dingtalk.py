import asyncio
import httpx
import secrets
import logging
from urllib.parse import urlencode
from datetime import datetime, timedelta, timezone
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

DINGTALK_AUTH_URL = "https://login.dingtalk.com/oauth2/auth"
DINGTALK_TOKEN_URL = "https://api.dingtalk.com/v1.0/oauth2/userAccessToken"
DINGTALK_USERINFO_URL = "https://api.dingtalk.com/v1.0/contact/users/me"

# OAuth state 存储（防止 CSRF 攻击）
_oauth_states: dict[str, datetime] = {}
STATE_EXPIRE_MINUTES = 10

# 共享的 HTTP 客户端（连接池复用）
_http_client: httpx.AsyncClient | None = None
_client_lock = asyncio.Lock()


async def get_http_client() -> httpx.AsyncClient:
    """获取共享的 HTTP 客户端（线程安全）"""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        async with _client_lock:
            # 双重检查，防止竞争条件
            if _http_client is None or _http_client.is_closed:
                _http_client = httpx.AsyncClient(
                    timeout=httpx.Timeout(30.0, connect=10.0),
                    limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
                )
    return _http_client


async def close_http_client():
    """关闭 HTTP 客户端（线程安全）"""
    global _http_client
    async with _client_lock:
        if _http_client is not None:
            await _http_client.aclose()
            _http_client = None


def get_auth_url() -> tuple[str, str]:
    """生成钉钉授权 URL 和 state 参数"""
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = datetime.now(timezone.utc)

    # 清理过期的 state
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=STATE_EXPIRE_MINUTES)
    expired = [k for k, v in _oauth_states.items() if v < cutoff]
    for k in expired:
        del _oauth_states[k]

    params = {
        "redirect_uri": settings.dingtalk_redirect_uri,
        "response_type": "code",
        "client_id": settings.dingtalk_app_key,
        "scope": "openid corpid",
        "prompt": "consent",
        "state": state,
    }
    auth_url = f"{DINGTALK_AUTH_URL}?{urlencode(params)}"
    return auth_url, state


def verify_state(state: str) -> bool:
    """验证 OAuth state 参数，验证后立即删除（一次性使用）"""
    if state not in _oauth_states:
        return False
    created = _oauth_states.pop(state)
    # 检查是否过期
    return (datetime.now(timezone.utc) - created).total_seconds() < STATE_EXPIRE_MINUTES * 60


async def get_access_token(code: str) -> dict:
    """获取访问令牌（带重试机制）"""
    client = await get_http_client()

    for attempt in range(3):
        try:
            resp = await client.post(
                DINGTALK_TOKEN_URL,
                json={
                    "clientId": settings.dingtalk_app_key,
                    "clientSecret": settings.dingtalk_app_secret,
                    "code": code,
                    "grantType": "authorization_code",
                },
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.TimeoutException as e:
            if attempt < 2:
                logger.warning(f"钉钉 API 超时，重试 {attempt + 1}/3: {e}")
                continue
            logger.error(f"钉钉 API 超时，已达最大重试次数: {e}")
            raise
        except httpx.HTTPStatusError as e:
            if e.response.status_code >= 500 and attempt < 2:
                logger.warning(f"钉钉 API 服务器错误 {e.response.status_code}，重试 {attempt + 1}/3")
                continue
            logger.error(f"钉钉 API 返回错误: {e.response.status_code} - {e.response.text}")
            raise


async def get_user_info(access_token: str) -> dict:
    """获取用户信息（带重试机制）"""
    client = await get_http_client()

    for attempt in range(3):
        try:
            resp = await client.get(
                DINGTALK_USERINFO_URL,
                headers={"x-acs-dingtalk-access-token": access_token},
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.TimeoutException as e:
            if attempt < 2:
                logger.warning(f"钉钉 API 超时，重试 {attempt + 1}/3: {e}")
                continue
            logger.error(f"钉钉 API 超时，已达最大重试次数: {e}")
            raise
        except httpx.HTTPStatusError as e:
            if e.response.status_code >= 500 and attempt < 2:
                logger.warning(f"钉钉 API 服务器错误 {e.response.status_code}，重试 {attempt + 1}/3")
                continue
            logger.error(f"钉钉 API 返回错误: {e.response.status_code} - {e.response.text}")
            raise
