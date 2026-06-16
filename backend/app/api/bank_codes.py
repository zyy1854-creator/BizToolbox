import os
import math
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Response, Request
from sqlalchemy import select, func, or_, and_, delete, text, literal_column
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert
from app.database import get_db
from app.models.user import User
from app.models.bank_code import BankCode
from app.schemas.bank_code import (
    BankCodeCreate, BankCodeUpdate, BankCodeOut,
    BankCodeListOut, ImportResult
)
from app.utils.dependencies import get_current_user, get_admin_user
from app.utils.audit import log_audit
from app.services.storage import save_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/bank-codes", tags=["bank-codes"])


@router.get("", response_model=BankCodeListOut)
async def list_bank_codes(
    bank_code: str | None = Query(None, description="精确联行号"),
    keyword: str | None = Query(None, description="关键词（支行名/银行名）"),
    bank_name: str | None = Query(None, description="银行名筛选"),
    province: str | None = Query(None, description="省份筛选"),
    city: str | None = Query(None, description="城市筛选"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """分页查询联行号（支持精确查询、模糊查询、地区筛选）"""
    stmt = select(BankCode)
    count_stmt = select(func.count(BankCode.id))

    # 精确联行号查询（最高优先级）
    if bank_code:
        stmt = stmt.where(BankCode.bank_code == bank_code)
        count_stmt = count_stmt.where(BankCode.bank_code == bank_code)
    else:
        conditions = []

        # 银行名筛选
        if bank_name:
            conditions.append(BankCode.bank_name == bank_name)

        # 地区筛选
        if province:
            conditions.append(BankCode.province == province)
        if city:
            conditions.append(BankCode.city == city)

        # 关键词模糊查询（支行名或银行名）
        use_pg_trgm = False
        if keyword:
            # 检测是否支持 pg_trgm（缓存检测结果在应用级别）
            if not hasattr(list_bank_codes, '_pg_trgm_checked'):
                try:
                    check_stmt = text("SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm'")
                    check_result = await db.execute(check_stmt)
                    list_bank_codes._pg_trgm_available = bool(check_result.fetchone())
                except Exception:
                    list_bank_codes._pg_trgm_available = False
                list_bank_codes._pg_trgm_checked = True
            use_pg_trgm = getattr(list_bank_codes, '_pg_trgm_available', False)

            # 对关键词进行长度限制
            keyword = keyword[:50] if len(keyword) > 50 else keyword

            if use_pg_trgm and len(keyword) >= 2:
                # 智能分词策略：按每2个字符拆分成非重叠片段
                # 例如 "招商合肥三孝口" → ["招商", "合肥", "孝口"]
                chunks = [keyword[i:i+2] for i in range(0, len(keyword), 2)]

                # 为每个片段创建匹配条件
                keyword_conditions = []
                for chunk in chunks:
                    # 转义 LIKE 通配符
                    chunk_escaped = chunk.replace('%', r'\%').replace('_', r'\_')
                    chunk_pattern = f"%{chunk_escaped}%"
                    keyword_conditions.append(
                        or_(
                            BankCode.branch_name.ilike(chunk_pattern),
                            BankCode.bank_name.ilike(chunk_pattern)
                        )
                    )
                # 所有片段都必须匹配（AND）
                conditions.append(and_(*keyword_conditions))
            else:
                # 降级到原有 ILIKE 搜索（单字符或 pg_trgm 不可用）
                keyword_escaped = keyword.replace('%', r'\%').replace('_', r'\_')
                keyword_pattern = f"%{keyword_escaped}%"
                conditions.append(
                    or_(
                        BankCode.branch_name.ilike(keyword_pattern),
                        BankCode.bank_name.ilike(keyword_pattern)
                    )
                )

        if conditions:
            stmt = stmt.where(and_(*conditions))
            count_stmt = count_stmt.where(and_(*conditions))

    # 获取总数
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    stmt = stmt.order_by(BankCode.bank_code).offset(offset).limit(page_size)

    result = await db.execute(stmt)
    items = result.scalars().all()

    return BankCodeListOut(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total > 0 else 0
    )


@router.get("/banks", response_model=list[str])
async def get_banks(
    response: Response,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """获取银行名称列表（用于筛选下拉框，缓存 1 小时）"""
    response.headers["Cache-Control"] = "private, max-age=3600"
    stmt = select(BankCode.bank_name).distinct().order_by(BankCode.bank_name)
    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


@router.get("/provinces", response_model=list[str])
async def get_provinces(
    response: Response,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """获取省份列表（缓存 1 小时）"""
    response.headers["Cache-Control"] = "private, max-age=3600"
    stmt = select(BankCode.province).distinct().order_by(BankCode.province)
    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


@router.get("/cities", response_model=list[str])
async def get_cities(
    response: Response,
    province: str = Query(..., description="省份名称"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """获取城市列表（按省份，缓存 1 小时）"""
    response.headers["Cache-Control"] = "private, max-age=3600"
    stmt = (
        select(BankCode.city)
        .distinct()
        .where(BankCode.province == province)
        .order_by(BankCode.city)
    )
    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


@router.get("/{bank_code_id}", response_model=BankCodeOut)
async def get_bank_code(
    bank_code_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """获取单条联行号详情"""
    stmt = select(BankCode).where(BankCode.id == bank_code_id)
    result = await db.execute(stmt)
    bank_code = result.scalar_one_or_none()
    if bank_code is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    return bank_code


@router.post("", response_model=BankCodeOut)
async def create_bank_code(
    data: BankCodeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """新增单条联行号"""
    # 检查联行号是否已存在
    stmt = select(BankCode).where(BankCode.bank_code == data.bank_code)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="联行号已存在")

    bank_code = BankCode(**data.model_dump())
    db.add(bank_code)
    await db.commit()
    await db.refresh(bank_code)
    return bank_code


@router.put("/{bank_code_id}", response_model=BankCodeOut)
async def update_bank_code(
    bank_code_id: int,
    data: BankCodeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """更新单条联行号"""
    stmt = select(BankCode).where(BankCode.id == bank_code_id)
    result = await db.execute(stmt)
    bank_code = result.scalar_one_or_none()
    if bank_code is None:
        raise HTTPException(status_code=404, detail="记录不存在")

    # 如果修改了联行号，检查是否重复
    if data.bank_code and data.bank_code != bank_code.bank_code:
        check_stmt = select(BankCode).where(BankCode.bank_code == data.bank_code)
        check_result = await db.execute(check_stmt)
        if check_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="联行号已存在")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(bank_code, key, value)

    await db.commit()
    await db.refresh(bank_code)
    return bank_code


@router.delete("/clear-all")
async def clear_all_bank_codes(
    request: Request,
    confirm: bool = Query(..., description="必须传 true 确认清空"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """清空全部联行号数据（危险操作）"""
    if not confirm:
        raise HTTPException(status_code=400, detail="需要确认参数")

    result = await db.execute(delete(BankCode))
    await log_audit(
        db=db, user=current_user, action="clear", resource_type="bank_code",
        detail=f"清空全部联行号数据（共 {result.rowcount} 条）",
        request=request,
    )
    await db.commit()

    return {"message": f"已清空 {result.rowcount} 条记录"}


@router.delete("/{bank_code_id}")
async def delete_bank_code(
    bank_code_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """删除单条联行号"""
    stmt = select(BankCode).where(BankCode.id == bank_code_id)
    result = await db.execute(stmt)
    bank_code = result.scalar_one_or_none()
    if bank_code is None:
        raise HTTPException(status_code=404, detail="记录不存在")

    code_value = bank_code.bank_code
    await db.delete(bank_code)
    await log_audit(
        db=db, user=current_user, action="delete", resource_type="bank_code",
        resource_id=bank_code_id, detail=f"删除联行号：{code_value}",
        request=request,
    )
    await db.commit()
    return {"message": "已删除"}


MAX_BATCH_DELETE = 100


@router.post("/batch-delete")
async def batch_delete_bank_codes(
    ids: list[int],
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """批量删除联行号"""
    if not ids:
        raise HTTPException(status_code=400, detail="请选择要删除的记录")
    if len(ids) > MAX_BATCH_DELETE:
        raise HTTPException(status_code=400, detail=f"一次最多删除 {MAX_BATCH_DELETE} 条记录")

    stmt = delete(BankCode).where(BankCode.id.in_(ids))
    result = await db.execute(stmt)
    await log_audit(
        db=db, user=current_user, action="delete", resource_type="bank_code",
        detail=f"批量删除联行号 {result.rowcount} 条",
        request=request,
    )
    await db.commit()

    return {"message": f"已删除 {result.rowcount} 条记录"}


@router.post("/import", response_model=ImportResult)
async def import_bank_codes(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """批量导入联行号（支持 .xlsx/.xls 文件）"""
    # 验证文件类型
    if not file.filename or not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="只支持 .xlsx 或 .xls 文件")

    # 保存上传文件到临时目录
    file_path = await save_upload(file, "bank-codes/import")

    try:
        # 使用 openpyxl 读取 Excel
        import openpyxl
        workbook = openpyxl.load_workbook(file_path, read_only=True)
        sheet = workbook.active

        success = 0
        failed = 0
        errors = []
        batch_size = 1000  # 每批处理 1000 行
        batch_data = []

        # 假设第一行是表头，从第二行开始读取
        # 列顺序：联行号、银行名、省名、市名、县名、支行名、地区码、银行编号
        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                # 跳过空行
                if not row or not row[0]:
                    continue

                bank_code_val = str(row[0]).strip() if row[0] else None
                if not bank_code_val:
                    continue

                # 收集数据
                batch_data.append({
                    'bank_code': bank_code_val,
                    'bank_name': str(row[1]).strip() if row[1] else "",
                    'province': str(row[2]).strip() if row[2] else "",
                    'city': str(row[3]).strip() if row[3] else "",
                    'county': str(row[4]).strip() if row[4] else None,
                    'branch_name': str(row[5]).strip() if row[5] else "",
                    'region_code': str(row[6]).strip() if row[6] else None,
                    'bank_code_short': str(row[7]).strip() if row[7] else None,
                })

                # 批量插入
                if len(batch_data) >= batch_size:
                    stmt = insert(BankCode.__table__).values(batch_data).on_conflict_do_update(
                        index_elements=['bank_code'],
                        set_={
                            'bank_name': insert(BankCode.__table__).excluded.bank_name,
                            'province': insert(BankCode.__table__).excluded.province,
                            'city': insert(BankCode.__table__).excluded.city,
                            'county': insert(BankCode.__table__).excluded.county,
                            'branch_name': insert(BankCode.__table__).excluded.branch_name,
                            'region_code': insert(BankCode.__table__).excluded.region_code,
                            'bank_code_short': insert(BankCode.__table__).excluded.bank_code_short,
                            'updated_at': func.now(),
                        }
                    )
                    await db.execute(stmt)
                    success += len(batch_data)
                    batch_data = []

            except Exception as e:
                failed += 1
                logger.warning(f"联行号导入第{row_num}行失败: {str(e)}")
                if len(errors) < 20:
                    errors.append(f"第{row_num}行数据异常")

        # 处理剩余数据
        if batch_data:
            stmt = insert(BankCode.__table__).values(batch_data).on_conflict_do_update(
                index_elements=['bank_code'],
                set_={
                    'bank_name': insert(BankCode.__table__).excluded.bank_name,
                    'province': insert(BankCode.__table__).excluded.province,
                    'city': insert(BankCode.__table__).excluded.city,
                    'county': insert(BankCode.__table__).excluded.county,
                    'branch_name': insert(BankCode.__table__).excluded.branch_name,
                    'region_code': insert(BankCode.__table__).excluded.region_code,
                    'bank_code_short': insert(BankCode.__table__).excluded.bank_code_short,
                    'updated_at': func.now(),
                }
            )
            await db.execute(stmt)
            success += len(batch_data)

        await log_audit(
            db=db, user=current_user, action="import", resource_type="bank_code",
            detail=f"批量导入联行号：成功 {success} 条，失败 {failed} 条",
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
        logger.error(f"联行号批量导入失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="联行号数据导入失败，请检查文件格式")
    finally:
        workbook.close()
        # 清理临时文件
        if os.path.exists(file_path):
            os.remove(file_path)
