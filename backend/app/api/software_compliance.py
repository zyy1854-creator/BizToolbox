from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.software_compliance import SoftwareCompliance, SoftwareComplianceApplication
from app.schemas.software_compliance import (
    SoftwareComplianceOut, SoftwareComplianceCreate, SoftwareComplianceUpdate,
    ApplicationCreate, ApplicationOut, ApplicationReview
)
from app.utils.dependencies import get_current_user, get_admin_user
from datetime import datetime, timezone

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
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """删除软件合规记录（管理员）"""
    result = await db.execute(select(SoftwareCompliance).where(SoftwareCompliance.id == item_id))
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    await db.delete(item)
    await db.commit()
    return {"message": "已删除"}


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

    await db.commit()
    await db.refresh(app)
    return app
