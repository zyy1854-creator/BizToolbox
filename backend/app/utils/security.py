from datetime import datetime, timedelta, timezone
from typing import Any
import os
import re
import logging
from jose import jwt, JWTError
import bcrypt
from app.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError as e:
        logger.warning(f"JWT 解码失败: {type(e).__name__}")
        return None


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def sanitize_filename(filename: str, max_length: int = 100) -> str:
    """安全地清理文件名，防止路径遍历攻击"""
    if not filename:
        return "unknown"
    safe = os.path.basename(filename)
    safe = re.sub(r'[^\w\-\.一-龥]', '_', safe)
    if len(safe) > max_length:
        name, ext = os.path.splitext(safe)
        safe = name[:max_length - 5] + ext
    return safe or "unknown"
