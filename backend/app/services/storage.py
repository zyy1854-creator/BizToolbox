import os
import uuid
import aiofiles
from datetime import datetime
from fastapi import UploadFile, HTTPException
from app.config import get_settings
from app.utils.security import sanitize_filename

settings = get_settings()

_MAGIC_BYTES = {
    b"MZ": [".exe", ".dll", ".msi"],
    b"PK": [".zip", ".docx", ".xlsx", ".jar"],
    b"Rar!": [".rar"],
    b"\x89PNG": [".png"],
    b"\xff\xd8\xff": [".jpg", ".jpeg"],
    b"GIF8": [".gif"],
    b"%PDF": [".pdf"],
    b"\xd0\xcf\x11\xe0": [".doc", ".xls"],
}

# 危险文件头拒绝列表（可能包含 XSS 或恶意脚本的文本类型）
_BLOCKED_MAGIC = {
    b"<?xml": ["html", "svg", "xml"],
    b"<!doct": ["html", "svg"],
    b"<html": ["html"],
    b"<svg": ["svg"],
}


def _validate_magic_bytes(filepath: str, declared_ext: str) -> bool:
    try:
        with open(filepath, "rb") as f:
            header = f.read(32)
    except OSError:
        return True  # Can't read, let it pass
    # 先检查拒绝列表
    header_lower = header.lower()
    for magic, exts in _BLOCKED_MAGIC.items():
        if header_lower.startswith(magic) and declared_ext.lower().lstrip('.') in exts:
            return False
    # 再检查已知白名单
    for magic, exts in _MAGIC_BYTES.items():
        if header.startswith(magic):
            return declared_ext.lower() in exts
    return True  # 未知非文本类型放行


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def _safe_filename(original: str) -> str:
    """生成安全的唯一文件名"""
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8]
    safe_name = sanitize_filename(original)
    return f"{ts}_{uid}_{safe_name}"


async def save_upload(file: UploadFile, subdir: str, max_size_mb: int | None = None) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(status_code=400, detail=f"不允许的文件类型: {ext}")

    target_dir = os.path.join(settings.upload_dir, subdir)
    _ensure_dir(target_dir)

    filename = _safe_filename(file.filename or "unknown")
    filepath = os.path.join(target_dir, filename)

    # 使用传入的限制或默认限制
    effective_limit = max_size_mb if max_size_mb is not None else settings.max_upload_size_mb
    max_bytes = effective_limit * 1024 * 1024
    total_size = 0

    async with aiofiles.open(filepath, "wb") as f:
        while chunk := await file.read(65536):  # 64KB chunks
            total_size += len(chunk)
            if total_size > max_bytes:
                await f.close()
                os.remove(filepath)
                raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({effective_limit}MB)")
            await f.write(chunk)

    if not _validate_magic_bytes(filepath, ext):
        # 文件类型不匹配，删除文件并拒绝
        try:
            os.remove(filepath)
        except OSError:
            pass
        raise HTTPException(
            status_code=400,
            detail="文件内容与扩展名不匹配，可能存在安全风险"
        )

    return filepath


async def delete_file(filepath: str):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except OSError:
        pass


def ensure_upload_dirs():
    dirs = [
        os.path.join(settings.upload_dir, "software"),
        os.path.join(settings.upload_dir, "shared-tools", "pending"),
        os.path.join(settings.upload_dir, "shared-tools", "published"),
        os.path.join(settings.upload_dir, "temp"),
    ]
    for d in dirs:
        _ensure_dir(d)
