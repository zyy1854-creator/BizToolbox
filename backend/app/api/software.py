import os
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy import select, update as sql_update, delete as sql_delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.software import Software, SoftwareVersion
from app.models.download_log import DownloadLog
from app.schemas.software import SoftwareCreate, SoftwareUpdate, SoftwareOut, SoftwareVersionOut, PlatformConfig
from app.utils.dependencies import get_current_user, get_admin_user
from app.utils.audit import log_audit
from app.services.storage import save_upload, delete_file
from app.services.download_service import create_download_token
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/software", tags=["software"])


@router.get("", response_model=list[SoftwareOut])
async def list_software(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Software).options(selectinload(Software.versions))
    if category:
        stmt = stmt.where(Software.category == category)
    stmt = stmt.order_by(Software.updated_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{software_id}", response_model=SoftwareOut)
async def get_software(
    software_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Software).options(selectinload(Software.versions)).where(Software.id == software_id)
    result = await db.execute(stmt)
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")
    return software


@router.get("/{software_id}/download-token")
async def get_download_token(
    software_id: int,
    platform: str = Query(..., description="平台名称: Windows/Mac/Linux/Android"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取软件下载链接"""
    # 查询软件
    stmt = select(Software).where(Software.id == software_id)
    result = await db.execute(stmt)
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")

    # 查询指定平台版本
    version_stmt = select(SoftwareVersion).where(
        SoftwareVersion.software_id == software_id,
        SoftwareVersion.platform == platform
    )
    version_result = await db.execute(version_stmt)
    version = version_result.scalar_one_or_none()

    if version is None:
        raise HTTPException(status_code=404, detail=f"该软件没有 {platform} 版本")

    # 外部链接，直接返回 URL（验证 URL 格式）
    if version.link_type == "external" and version.download_url:
        from urllib.parse import urlparse
        parsed = urlparse(version.download_url)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            raise HTTPException(status_code=400, detail="无效的外部链接")
        return {"download_url": version.download_url, "external": True}

    # 本地文件
    if not version.file_path or not os.path.exists(version.file_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # 更新下载计数
    await db.execute(
        sql_update(SoftwareVersion)
        .where(SoftwareVersion.id == version.id)
        .values(download_count=SoftwareVersion.download_count + 1)
    )
    await db.execute(
        sql_update(Software)
        .where(Software.id == software_id)
        .values(download_count=Software.download_count + 1)
    )
    db.add(DownloadLog(user_id=current_user.id, resource_type="software", resource_id=software.id))
    await db.commit()

    # 生成临时下载 token
    ext = os.path.splitext(version.file_path)[1]
    filename = f"{software.name}_{platform}{ext}"
    token = create_download_token(version.file_path, filename, current_user.id)

    return {"download_url": f"/api/tools/download/{token}", "external": False}


@router.post("", response_model=SoftwareOut)
async def create_software(
    name: str = Form(...),
    version: str | None = Form(None),
    description: str | None = Form(None),
    category: str = Form(...),
    platforms: str = Form(..., description="JSON数组: [{platform, link_type, download_url?}]"),
    files: list[UploadFile] = File([]),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """创建软件（支持多平台版本）"""
    # 解析并验证平台配置
    try:
        raw_configs = json.loads(platforms)
        platform_configs = [PlatformConfig(**c) for c in raw_configs]
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="platforms 格式错误")
    except ValueError as e:
        logger.warning(f"创建软件时平台配置无效: {str(e)}")
        raise HTTPException(status_code=400, detail="平台配置无效，请检查提交的数据")

    if not platform_configs:
        raise HTTPException(status_code=400, detail="至少需要添加一个平台版本")

    # 创建软件主记录
    software = Software(
        name=name,
        version=version,
        description=description,
        category=category,
        link_type="multi",  # 标记为多平台
        created_by=current_user.id,
    )
    db.add(software)
    await db.flush()  # 获取 ID

    # 创建各平台版本
    file_index = 0
    uploaded_files = []  # 跟踪已上传的文件，用于 commit 失败时清理
    for config in platform_configs:
        platform = config.platform
        link_type = config.link_type

        if not platform or not link_type:
            continue

        sv = SoftwareVersion(
            software_id=software.id,
            platform=platform,
            link_type=link_type,
        )

        if link_type == "internal" and config.has_new_file:
            if file_index < len(files) and files[file_index].filename:
                file_path = await save_upload(files[file_index], f"software/{software.id}", settings.software_max_upload_size_mb)
                sv.file_path = file_path
                sv.file_size = os.path.getsize(file_path)
                uploaded_files.append(file_path)
                file_index += 1
        elif link_type == "external":
            sv.download_url = config.download_url

        db.add(sv)

    try:
        await db.commit()
    except Exception:
        # commit 失败时清理已上传的文件（保护每次 delete_file 调用，避免循环中断）
        for fp in uploaded_files:
            try:
                await delete_file(fp)
            except Exception:
                logger.warning(f"清理上传文件失败: {fp}")
        raise
    await db.refresh(software)

    # 重新查询以加载 versions 关联
    stmt = select(Software).options(selectinload(Software.versions)).where(Software.id == software.id)
    result = await db.execute(stmt)
    return result.scalar_one()


@router.put("/{software_id}", response_model=SoftwareOut)
async def update_software(
    software_id: int,
    name: str | None = Form(None),
    version: str | None = Form(None),
    description: str | None = Form(None),
    category: str | None = Form(None),
    platforms: str | None = Form(None, description="JSON数组: [{id?, platform, link_type, download_url?, delete?}]"),
    files: list[UploadFile] = File([]),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """更新软件（支持多平台版本）"""
    # 查询软件
    stmt = select(Software).options(selectinload(Software.versions)).where(Software.id == software_id)
    result = await db.execute(stmt)
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")

    # 更新基本信息
    if name is not None:
        software.name = name
    if version is not None:
        software.version = version
    if description is not None:
        software.description = description
    if category is not None:
        software.category = category

    # 处理平台版本
    if platforms:
        try:
            raw_configs = json.loads(platforms)
            platform_configs = [PlatformConfig(**c) for c in raw_configs]
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="platforms 格式错误")
        except ValueError as e:
            logger.warning(f"更新软件时平台配置无效: {str(e)}")
            raise HTTPException(status_code=400, detail="平台配置无效，请检查提交的数据")

        file_index = 0
        uploaded_files = []  # 跟踪新上传的文件，用于 commit 失败时清理
        old_files_to_delete = []  # 跟踪旧文件，commit 成功后再删除（避免 commit 失败旧文件不可恢复）
        existing_versions = {v.id: v for v in software.versions}
        processed_ids = set()

        for config in platform_configs:
            version_id = config.id
            platform = config.platform
            link_type = config.link_type
            should_delete = config.delete

            # 删除现有版本（文件延迟到 commit 后删除）
            if version_id and should_delete and version_id in existing_versions:
                sv = existing_versions[version_id]
                if sv.file_path:
                    old_files_to_delete.append(sv.file_path)
                await db.delete(sv)
                processed_ids.add(version_id)
                continue

            # 更新现有版本
            if version_id and version_id in existing_versions:
                sv = existing_versions[version_id]
                if platform:
                    sv.platform = platform
                if link_type:
                    sv.link_type = link_type

                if link_type == "internal" and config.has_new_file:
                    if file_index < len(files) and files[file_index].filename:
                        if sv.file_path:
                            old_files_to_delete.append(sv.file_path)
                        sv.file_path = await save_upload(files[file_index], f"software/{software_id}", settings.software_max_upload_size_mb)
                        sv.file_size = os.path.getsize(sv.file_path)
                        uploaded_files.append(sv.file_path)
                        file_index += 1
                elif link_type == "external":
                    sv.download_url = config.download_url
                    if sv.file_path:
                        old_files_to_delete.append(sv.file_path)
                        sv.file_path = None
                        sv.file_size = None

                processed_ids.add(version_id)
                continue

            # 创建新版本
            if platform and link_type and not should_delete:
                sv = SoftwareVersion(
                    software_id=software_id,
                    platform=platform,
                    link_type=link_type,
                )

                if link_type == "internal" and config.has_new_file:
                    if file_index < len(files) and files[file_index].filename:
                        sv.file_path = await save_upload(files[file_index], f"software/{software_id}", settings.software_max_upload_size_mb)
                        sv.file_size = os.path.getsize(sv.file_path)
                        uploaded_files.append(sv.file_path)
                        file_index += 1
                elif link_type == "external":
                    sv.download_url = config.download_url

                db.add(sv)

    try:
        await db.commit()
    except Exception:
        # commit 失败时只清理新上传的文件（旧文件未删除，不需要恢复）
        for fp in uploaded_files:
            try:
                await delete_file(fp)
            except Exception:
                logger.warning(f"清理上传文件失败: {fp}")
        raise
    else:
        # commit 成功后安全删除旧文件
        for fp in old_files_to_delete:
            await delete_file(fp)
    await db.refresh(software)

    # 重新查询以加载 versions 关联
    stmt = select(Software).options(selectinload(Software.versions)).where(Software.id == software.id)
    result = await db.execute(stmt)
    return result.scalar_one()


@router.delete("/{software_id}")
async def delete_software(
    software_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """删除软件及其所有版本"""
    stmt = select(Software).options(selectinload(Software.versions)).where(Software.id == software_id)
    result = await db.execute(stmt)
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")

    software_name = software.name

    # 删除所有版本的文件
    for version in software.versions:
        if version.file_path:
            await delete_file(version.file_path)

    # 保留旧字段的文件（如果有）
    if software.file_path:
        await delete_file(software.file_path)

    await db.delete(software)
    await log_audit(
        db=db, user=current_user, action="delete", resource_type="software",
        resource_id=software_id, detail=f"删除软件：{software_name}",
        request=request,
    )
    await db.commit()
    return {"message": "已删除"}
