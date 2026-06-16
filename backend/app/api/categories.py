from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryOut
from app.utils.dependencies import get_current_user, get_admin_user
from app.utils.audit import log_audit

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
async def list_categories(
    type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Category)
    if type:
        stmt = stmt.where(Category.type == type)
    stmt = stmt.order_by(Category.sort_order)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=CategoryOut)
async def create_category(
    body: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    category = Category(name=body.name, type=body.type, sort_order=body.sort_order)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category


@router.put("/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    body: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if category is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    if body.name is not None:
        category.name = body.name
    if body.type is not None:
        category.type = body.type
    if body.sort_order is not None:
        category.sort_order = body.sort_order
    await db.commit()
    await db.refresh(category)
    return category


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if category is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    category_name = category.name
    await db.delete(category)
    await log_audit(
        db=db, user=current_user, action="delete", resource_type="category",
        resource_id=category_id, detail=f"删除分类：{category_name}",
        request=request,
    )
    await db.commit()
    return {"message": "已删除"}
