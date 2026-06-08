from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from app.models.user import User
from app.config import get_settings
from app.services.dingtalk import get_access_token, get_user_info

settings = get_settings()


async def authenticate_dingtalk_user(db: AsyncSession, code: str) -> tuple[User, str]:
    from app.utils.security import create_access_token

    token_data = await get_access_token(code)
    access_token = token_data["accessToken"]
    user_info = await get_user_info(access_token)

    dingtalk_id = user_info["openId"]
    username = user_info.get("nick", dingtalk_id)
    email = user_info.get("email", None)
    avatar = user_info.get("avatarUrl", None)

    result = await db.execute(select(User).where(User.dingtalk_id == dingtalk_id))
    user = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if user is None:
        # 新用户：创建并设置登录时间
        is_admin = (dingtalk_id == settings.initial_admin_dingtalk_id)
        user = User(
            dingtalk_id=dingtalk_id,
            username=username,
            email=email,
            avatar=avatar,
            is_admin=is_admin,
            is_active=True,
            last_login_at=now,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        # 已有用户：钉钉登录成功自动激活，更新登录时间
        user.username = username
        user.is_active = True  # 钉钉登录成功自动激活
        user.last_login_at = now
        if email:
            user.email = email
        if avatar:
            user.avatar = avatar
        await db.commit()
        await db.refresh(user)

    jwt_token = create_access_token({"sub": str(user.id)})
    return user, jwt_token
