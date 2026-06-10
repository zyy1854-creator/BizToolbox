from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut, UserAdminUpdate, UserCreate, UserActiveUpdate, UserListOut
from app.utils.dependencies import get_admin_user
from app.utils.security import hash_password

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=UserListOut)
async def list_users(
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(20, ge=1, le=100, description="返回的记录数"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """获取用户列表（分页）"""
    # 获取总数
    count_result = await db.execute(select(func.count(User.id)))
    total = count_result.scalar()

    # 获取分页数据
    result = await db.execute(
        select(User)
        .order_by(User.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    users = result.scalars().all()

    return UserListOut(
        items=users,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=UserOut)
async def create_user(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    result = await db.execute(select(User).where(User.username == body.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(
        username=body.username,
        hashed_password=hash_password(body.password),
        email=body.email,
        is_admin=body.is_admin,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.put("/{user_id}/admin", response_model=UserOut)
async def toggle_admin(
    user_id: int,
    body: UserAdminUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能修改自己的管理员状态")
    # 保护最后一个管理员
    if body.is_admin is False:
        result = await db.execute(select(func.count(User.id)).where(User.is_admin == True))
        admin_count = result.scalar()
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="至少需要保留一位管理员")
    user.is_admin = body.is_admin
    await db.commit()
    await db.refresh(user)
    return user


@router.put("/{user_id}/active", response_model=UserOut)
async def toggle_active(
    user_id: int,
    body: UserActiveUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """停用/激活用户"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能修改自己的状态")
    if user.is_admin:
        raise HTTPException(status_code=400, detail="不能停用管理员账号")

    user.is_active = body.is_active
    await db.commit()
    await db.refresh(user)
    return user
