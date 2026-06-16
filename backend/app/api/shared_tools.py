import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from app.database import get_db
from app.models.user import User
from app.models.shared_tool import SharedTool
from app.models.download_log import DownloadLog
from app.schemas.shared_tool import SharedToolOut, SharedToolReject
from app.utils.dependencies import get_current_user, get_admin_user
from app.utils.audit import log_audit
from app.services.storage import save_upload, delete_file
from app.services.download_service import create_download_token
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/shared-tools", tags=["shared-tools"])


@router.get("", response_model=list[SharedToolOut])
async def list_shared_tools(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(SharedTool).where(SharedTool.status == "approved")
    if category:
        stmt = stmt.where(SharedTool.category == category)
    stmt = stmt.order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/my", response_model=list[SharedToolOut])
async def my_shared_tools(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(SharedTool).where(SharedTool.uploaded_by == current_user.id).order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=SharedToolOut)
async def upload_shared_tool(
    name: str = Form(...),
    description: str | None = Form(None),
    category: str = Form(...),
    os_type: str | None = Form(None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    file_path = await save_upload(file, "shared-tools/pending", settings.shared_tool_max_upload_size_mb)
    file_size = os.path.getsize(file_path)

    tool = SharedTool(
        name=name,
        description=description,
        category=category,
        os_type=os_type,
        file_path=file_path,
        file_size=file_size,
        status="pending",
        uploaded_by=current_user.id,
    )
    db.add(tool)
    try:
        await db.commit()
        await db.refresh(tool)
    except Exception:
        await delete_file(file_path)
        raise
    return tool


@router.get("/{tool_id}/download-token")
async def get_download_token(
    tool_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取已审核工具的下载链接"""
    stmt = select(SharedTool).where(SharedTool.id == tool_id, SharedTool.status == "approved")
    result = await db.execute(stmt)
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在或未审核通过")

    # 记录下载日志
    db.add(DownloadLog(user_id=current_user.id, resource_type="shared_tool", resource_id=tool.id))
    await db.commit()

    if not tool.file_path or not os.path.exists(tool.file_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # 生成临时下载 token
    ext = os.path.splitext(tool.file_path)[1]
    filename = tool.name + ext
    token = create_download_token(tool.file_path, filename, current_user.id)

    return {"download_url": f"/api/tools/download/{token}"}


@router.get("/{tool_id}/pending-download-token")
async def get_pending_download_token(
    tool_id: int,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    """获取待审核工具的下载链接（管理员专用）"""
    stmt = select(SharedTool).where(SharedTool.id == tool_id, SharedTool.status == "pending")
    result = await db.execute(stmt)
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="待审核工具不存在")

    if not tool.file_path or not os.path.exists(tool.file_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # 生成临时下载 token
    ext = os.path.splitext(tool.file_path)[1]
    filename = tool.name + ext
    token = create_download_token(tool.file_path, filename, admin_user.id)

    return {"download_url": f"/api/tools/download/{token}"}


@router.get("/pending", response_model=list[SharedToolOut])
async def list_pending(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    stmt = select(SharedTool).where(SharedTool.status == "pending").order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/{tool_id}/approve", response_model=SharedToolOut)
async def approve_tool(
    tool_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(SharedTool).where(SharedTool.id == tool_id))
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在")
    if tool.status != "pending":
        raise HTTPException(status_code=400, detail="只能审核待审核状态的工具")

    published_dir = os.path.join(settings.upload_dir, "shared-tools", "published")
    new_path = os.path.join(published_dir, os.path.basename(tool.file_path))
    shutil.move(tool.file_path, new_path)
    tool.file_path = new_path

    tool.status = "approved"
    tool.reviewed_by = current_user.id
    tool.reviewed_at = datetime.now(timezone.utc)
    await log_audit(
        db=db, user=current_user, action="approve", resource_type="shared_tool",
        resource_id=tool_id, detail=f"审核通过：{tool.name}",
        request=request,
    )
    await db.commit()
    await db.refresh(tool)
    return tool


@router.post("/{tool_id}/reject", response_model=SharedToolOut)
async def reject_tool(
    tool_id: int,
    body: SharedToolReject,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(SharedTool).where(SharedTool.id == tool_id))
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在")
    if tool.status != "pending":
        raise HTTPException(status_code=400, detail="只能审核待审核状态的工具")

    tool.status = "rejected"
    tool.reject_reason = body.reason
    tool.reviewed_by = current_user.id
    tool.reviewed_at = datetime.now(timezone.utc)
    if os.path.exists(tool.file_path):
        await delete_file(tool.file_path)
    await log_audit(
        db=db, user=current_user, action="reject", resource_type="shared_tool",
        resource_id=tool_id, detail=f"驳回工具：{tool.name}，原因：{body.reason}",
        request=request,
    )
    await db.commit()
    await db.refresh(tool)
    return tool


@router.delete("/{tool_id}")
async def delete_shared_tool(
    tool_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除工具（管理员可删除任意工具，普通用户只能删除自己的待审核/已驳回工具）"""
    result = await db.execute(select(SharedTool).where(SharedTool.id == tool_id))
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在")

    # 管理员可删除任意工具
    if not current_user.is_admin:
        # 普通用户的限制检查
        if tool.uploaded_by != current_user.id:
            raise HTTPException(status_code=403, detail="只能删除自己上传的工具")
        if tool.status == "approved":
            raise HTTPException(status_code=400, detail="已审核通过的工具不能删除")

    tool_name = tool.name
    if tool.file_path and os.path.exists(tool.file_path):
        await delete_file(tool.file_path)

    await db.delete(tool)
    # 仅记录管理员删除操作（普通用户删自己的工具是合法行为，不必审计）
    if current_user.is_admin:
        await log_audit(
            db=db, user=current_user, action="delete", resource_type="shared_tool",
            resource_id=tool_id, detail=f"删除共享工具：{tool_name}",
            request=request,
        )
    await db.commit()
    return {"message": "已删除"}
