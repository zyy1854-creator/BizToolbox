import httpx
import secrets
from urllib.parse import urlencode
from datetime import datetime, timedelta
from app.config import get_settings

settings = get_settings()

DINGTALK_AUTH_URL = "https://login.dingtalk.com/oauth2/auth"
DINGTALK_TOKEN_URL = "https://api.dingtalk.com/v1.0/oauth2/userAccessToken"
DINGTALK_USERINFO_URL = "https://api.dingtalk.com/v1.0/contact/users/me"

# OAuth state 存储（防止 CSRF 攻击）
_oauth_states: dict[str, datetime] = {}
STATE_EXPIRE_MINUTES = 10


def get_auth_url() -> tuple[str, str]:
    """生成钉钉授权 URL 和 state 参数"""
    state = secrets.token_urlsafe(32)
    _oauth_states[state] = datetime.now()

    # 清理过期的 state
    cutoff = datetime.now() - timedelta(minutes=STATE_EXPIRE_MINUTES)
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
    return (datetime.now() - created).total_seconds() < STATE_EXPIRE_MINUTES * 60


async def get_access_token(code: str) -> dict:
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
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


async def get_user_info(access_token: str) -> dict:
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
        resp = await client.get(
            DINGTALK_USERINFO_URL,
            headers={"x-acs-dingtalk-access-token": access_token},
        )
        resp.raise_for_status()
        return resp.json()
