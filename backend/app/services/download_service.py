"""通用下载服务 - 临时下载 token 管理"""
import secrets
import threading
from datetime import datetime, timedelta, timezone
from typing import Optional

# 内存中存储临时下载 token 和 SSE token
_download_tokens: dict[str, dict] = {}
_token_lock = threading.RLock()  # 可重入锁，支持嵌套调用
MAX_TOKENS = 10000  # 最大 token 数量


def create_download_token(file_path: str, filename: str, user_id: int, expires_minutes: int = 5) -> str:
    """
    创建临时下载 token

    Args:
        file_path: 文件绝对路径
        filename: 下载时显示的文件名
        user_id: 用户 ID
        expires_minutes: 过期时间（分钟）

    Returns:
        token: 临时下载 token

    Raises:
        RuntimeError: token 字典已满
    """
    with _token_lock:
        # 检查字典大小，超过限制时先清理过期 token
        if len(_download_tokens) >= MAX_TOKENS:
            cleanup_expired_tokens()  # 已在锁内，使用 RLock 避免死锁
            if len(_download_tokens) >= MAX_TOKENS:
                raise RuntimeError("下载服务繁忙，请稍后重试")

        token = secrets.token_urlsafe(32)
        _download_tokens[token] = {
            "type": "download",
            "file_path": file_path,
            "filename": filename,
            "user_id": user_id,
            "expires": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
        }
        return token


def get_download_info(token: str) -> Optional[dict]:
    """
    获取下载信息并验证 token

    Args:
        token: 临时下载 token

    Returns:
        dict: 包含 file_path, filename, user_id 的字典，验证失败返回 None
    """
    with _token_lock:
        token_data = _download_tokens.get(token)
        if not token_data or token_data.get("type") != "download":
            return None

        if datetime.now(timezone.utc) > token_data["expires"]:
            del _download_tokens[token]
            return None

        # 改为限时多次使用（支持断点续传），最多使用 5 次
        token_data["use_count"] = token_data.get("use_count", 0) + 1
        if token_data["use_count"] >= 5:
            del _download_tokens[token]

        return {
            "file_path": token_data["file_path"],
            "filename": token_data["filename"],
            "user_id": token_data["user_id"],
        }


def create_sse_token(user_id: int, task_id: str, expires_minutes: int = 10) -> str:
    """
    创建专用的 SSE 访问 token（避免 JWT 通过 URL 传递）

    Args:
        user_id: 用户 ID
        task_id: 任务 ID
        expires_minutes: 过期时间（分钟）

    Returns:
        token: SSE token
    """
    with _token_lock:
        # 检查字典大小，超过限制时先清理过期 token
        if len(_download_tokens) >= MAX_TOKENS:
            cleanup_expired_tokens()
            if len(_download_tokens) >= MAX_TOKENS:
                raise RuntimeError("SSE 服务繁忙，请稍后重试")

        token = secrets.token_urlsafe(32)
        _download_tokens[token] = {
            "type": "sse",
            "user_id": user_id,
            "task_id": task_id,
            "expires": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
        }
        return token


def verify_sse_token(token: str, task_id: str) -> Optional[int]:
    """
    验证 SSE token

    Args:
        token: SSE token
        task_id: 任务 ID

    Returns:
        user_id 或 None
    """
    with _token_lock:
        token_data = _download_tokens.get(token)
        if not token_data or token_data.get("type") != "sse":
            return None

        if datetime.now(timezone.utc) > token_data["expires"]:
            del _download_tokens[token]
            return None

        if token_data["task_id"] != task_id:
            return None

        return token_data["user_id"]


def cleanup_expired_tokens():
    """清理过期 token（可定时调用）"""
    with _token_lock:
        now = datetime.now(timezone.utc)
        expired = [k for k, v in _download_tokens.items() if v["expires"] < now]
        for k in expired:
            del _download_tokens[k]
