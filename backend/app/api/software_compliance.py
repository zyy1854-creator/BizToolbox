from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Request
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert
from app.database import get_db
from app.models.user import User
from app.models.software_compliance import SoftwareCompliance, SoftwareComplianceApplication
from app.schemas.software_compliance import (
    SoftwareComplianceOut, SoftwareComplianceCreate, SoftwareComplianceUpdate,
    ApplicationCreate, ApplicationOut, ApplicationReview, ImportResult
)
from app.utils.dependencies import get_current_user, get_admin_user
from app.utils.audit import log_audit
from app.services.storage import save_upload
from datetime import datetime, timezone
import os
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/software-compliance", tags=["software-compliance"])


# ===== 软件合规清单 API =====

@router.get("/list", response_model=list[SoftwareComplianceOut])
async def list_software_compliance(
    keyword: str | None = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """查询软件合规清单（支持模糊搜索）"""
    stmt = select(SoftwareCompliance).order_by(SoftwareCompliance.id)
    if keyword:
        # 转义 LIKE 通配符，防止通配符注入
        escaped = keyword.replace('%', '\\%').replace('_', '\\_')
        pattern = f"%{escaped}%"
        stmt = stmt.where(
            or_(
                SoftwareCompliance.name.ilike(pattern, escape='\\'),
                SoftwareCompliance.publisher.ilike(pattern, escape='\\'),
                SoftwareCompliance.category.ilike(pattern, escape='\\'),
            )
        )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=SoftwareComplianceOut)
async def create_software_compliance(
    body: SoftwareComplianceCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """新增软件合规记录（管理员）"""
    item = SoftwareCompliance(**body.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/{item_id}", response_model=SoftwareComplianceOut)
async def update_software_compliance(
    item_id: int,
    body: SoftwareComplianceUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """更新软件合规记录（管理员）"""
    result = await db.execute(select(SoftwareCompliance).where(SoftwareCompliance.id == item_id))
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/{item_id}")
async def delete_software_compliance(
    item_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """删除软件合规记录（管理员）"""
    result = await db.execute(select(SoftwareCompliance).where(SoftwareCompliance.id == item_id))
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    item_name = item.name
    await db.delete(item)
    await log_audit(
        db=db, user=current_user, action="delete", resource_type="compliance",
        resource_id=item_id, detail=f"删除合规记录：{item_name}",
        request=request,
    )
    await db.commit()
    return {"message": "已删除"}


@router.post("/import", response_model=ImportResult)
async def import_software_compliance(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """批量导入软件合规记录（支持 .xlsx/.xls 文件）"""
    if not file.filename or not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="只支持 .xlsx 或 .xls 文件")

    file_path = await save_upload(file, "software-compliance/import")

    try:
        import openpyxl
        workbook = openpyxl.load_workbook(file_path, read_only=True)
        sheet = workbook.active

        success = 0
        failed = 0
        errors = []
        batch_size = 500
        batch_data = []

        def parse_open_source(value) -> str:
            """解析是否开源字段"""
            if value is None:
                return "unknown"
            val = str(value).strip().lower()
            if val in ("是", "yes", "true", "1"):
                return "yes"
            elif val in ("否", "no", "false", "0"):
                return "no"
            elif val in ("未知", "unknown"):
                return "unknown"
            return "unknown"

        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                if not row or not row[0]:
                    continue

                name = str(row[0]).strip() if row[0] else None
                if not name:
                    continue

                batch_data.append({
                    'name': name,
                    'version': str(row[1]).strip() if row[1] else None,
                    'publisher': str(row[2]).strip() if row[2] else None,
                    'is_open_source': parse_open_source(row[3]),
                    'country': str(row[4]).strip() if row[4] else None,
                    'usage': str(row[5]).strip() if row[5] else None,
                    'usage_type': str(row[6]).strip() if row[6] else None,
                    'category': str(row[7]).strip() if row[7] else None,
                    'alternatives': str(row[8]).strip() if row[8] else None,
                    'remarks': str(row[9]).strip() if row[9] else None,
                })

                if len(batch_data) >= batch_size:
                    stmt = insert(SoftwareCompliance.__table__).values(batch_data).on_conflict_do_update(
                        index_elements=['name'],
                        set_={
                            'version': insert(SoftwareCompliance.__table__).excluded.version,
                            'publisher': insert(SoftwareCompliance.__table__).excluded.publisher,
                            'is_open_source': insert(SoftwareCompliance.__table__).excluded.is_open_source,
                            'country': insert(SoftwareCompliance.__table__).excluded.country,
                            'usage': insert(SoftwareCompliance.__table__).excluded.usage,
                            'usage_type': insert(SoftwareCompliance.__table__).excluded.usage_type,
                            'category': insert(SoftwareCompliance.__table__).excluded.category,
                            'alternatives': insert(SoftwareCompliance.__table__).excluded.alternatives,
                            'remarks': insert(SoftwareCompliance.__table__).excluded.remarks,
                            'updated_at': datetime.now(timezone.utc),
                        }
                    )
                    await db.execute(stmt)
                    success += len(batch_data)
                    batch_data = []

            except Exception as e:
                failed += 1
                logger.warning(f"合规导入第{row_num}行失败: {str(e)}")
                if len(errors) < 20:
                    errors.append(f"第{row_num}行数据异常")

        if batch_data:
            stmt = insert(SoftwareCompliance.__table__).values(batch_data).on_conflict_do_update(
                index_elements=['name'],
                set_={
                    'version': insert(SoftwareCompliance.__table__).excluded.version,
                    'publisher': insert(SoftwareCompliance.__table__).excluded.publisher,
                    'is_open_source': insert(SoftwareCompliance.__table__).excluded.is_open_source,
                    'country': insert(SoftwareCompliance.__table__).excluded.country,
                    'usage': insert(SoftwareCompliance.__table__).excluded.usage,
                    'usage_type': insert(SoftwareCompliance.__table__).excluded.usage_type,
                    'category': insert(SoftwareCompliance.__table__).excluded.category,
                    'alternatives': insert(SoftwareCompliance.__table__).excluded.alternatives,
                    'remarks': insert(SoftwareCompliance.__table__).excluded.remarks,
                    'updated_at': datetime.now(timezone.utc),
                }
            )
            await db.execute(stmt)
            success += len(batch_data)

        await log_audit(
            db=db, user=current_user, action="import", resource_type="compliance",
            detail=f"批量导入合规数据：成功 {success} 条，失败 {failed} 条",
            request=request,
        )
        await db.commit()

        return ImportResult(
            success=success,
            failed=failed,
            errors=errors,
            total=success + failed
        )

    except Exception as e:
        await db.rollback()
        logger.error(f"合规数据批量导入失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="合规数据导入失败，请检查文件格式")
    finally:
        workbook.close()
        if os.path.exists(file_path):
            os.remove(file_path)


# ===== 软件合规申请 API =====

@router.post("/applications", response_model=ApplicationOut)
async def submit_application(
    body: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """提交软件合规申请"""
    application = SoftwareComplianceApplication(
        user_id=current_user.id,
        **body.model_dump()
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)
    return application


@router.get("/applications/my", response_model=list[ApplicationOut])
async def get_my_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看自己提交的申请"""
    result = await db.execute(
        select(SoftwareComplianceApplication)
        .where(SoftwareComplianceApplication.user_id == current_user.id)
        .order_by(SoftwareComplianceApplication.created_at.desc())
    )
    return result.scalars().all()


@router.get("/applications/pending", response_model=list[ApplicationOut])
async def get_pending_applications(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """查看待审核申请（管理员）"""
    result = await db.execute(
        select(SoftwareComplianceApplication)
        .where(SoftwareComplianceApplication.status == "pending")
        .order_by(SoftwareComplianceApplication.created_at.desc())
    )
    return result.scalars().all()


@router.put("/applications/{app_id}/review", response_model=ApplicationOut)
async def review_application(
    app_id: int,
    body: ApplicationReview,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """审核申请（管理员）"""
    result = await db.execute(
        select(SoftwareComplianceApplication).where(SoftwareComplianceApplication.id == app_id)
    )
    app = result.scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app.status != "pending":
        raise HTTPException(status_code=400, detail="该申请已审核")

    app.status = body.status
    app.review_comment = body.review_comment
    app.reviewer_id = current_user.id
    app.reviewed_at = datetime.now(timezone.utc)

    # 审批通过时自动添加到合规清单
    if body.status == "approved":
        compliance_item = SoftwareCompliance(
            name=app.software_name,
            version=app.version,
            publisher=app.publisher,
            is_open_source=app.is_open_source,
            country=app.country,
            usage=app.usage,
            usage_type=app.usage_type,
            category=app.category,
            alternatives=app.alternatives,
            remarks=app.remarks,
        )
        db.add(compliance_item)

    await log_audit(
        db=db, user=current_user, action=body.status, resource_type="compliance",
        resource_id=app_id,
        detail=f"审核合规申请：{app.software_name}（{'通过' if body.status == 'approved' else '驳回'}）",
        request=request,
    )
    await db.commit()
    await db.refresh(app)
    return app
