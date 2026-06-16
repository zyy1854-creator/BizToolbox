"""数据统计 API（管理员专用）"""
from datetime import datetime, timezone, timedelta, date
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.software import Software
from app.models.shared_tool import SharedTool
from app.models.download_log import DownloadLog
from app.utils.dependencies import get_admin_user

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/overview")
async def get_stats_overview(
    start_date: date | None = Query(None, description="开始日期 YYYY-MM-DD"),
    end_date: date | None = Query(None, description="结束日期 YYYY-MM-DD"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """获取数据统计概览（支持自定义时间范围）"""
    now = datetime.now(timezone.utc)

    # 构建 download_logs 的时间筛选条件
    # 前端发送的日期是用户本地时间（中国 UTC+8），需要转换为 UTC
    china_tz = timezone(timedelta(hours=8))
    time_filters = []
    if start_date:
        # start_date 当天 00:00 中国时间 → 转为 UTC
        start_dt = datetime.combine(start_date, datetime.min.time(), tzinfo=china_tz).astimezone(timezone.utc)
        time_filters.append(DownloadLog.downloaded_at >= start_dt)
    if end_date:
        # end_date 当天也算，所以加一天作为上限，转为 UTC
        next_day = end_date + timedelta(days=1)
        end_dt = datetime.combine(next_day, datetime.min.time(), tzinfo=china_tz).astimezone(timezone.utc)
        time_filters.append(DownloadLog.downloaded_at < end_dt)

    # ---- 1. 在线工具使用统计 ----
    # 工具列表（硬编码，与 tools.py /list 一致）
    TOOLS_LIST = [
        {"id": "password-generator", "name": "密码生成器", "type": "frontend"},
        {"id": "json-formatter", "name": "JSON格式化", "type": "frontend"},
        {"id": "base64", "name": "Base64编解码", "type": "frontend"},
        {"id": "url-codec", "name": "URL编解码", "type": "frontend"},
        {"id": "timestamp", "name": "时间戳转换", "type": "frontend"},
        {"id": "regex", "name": "正则测试", "type": "frontend"},
        {"id": "pdf-to-word", "name": "PDF转Word", "type": "backend"},
        {"id": "word-to-pdf", "name": "Word转PDF", "type": "backend"},
        {"id": "image-to-pdf", "name": "图片转PDF", "type": "backend"},
        {"id": "excel-merge", "name": "Excel合并", "type": "backend"},
        {"id": "excel-split", "name": "Excel拆分", "type": "backend"},
        {"id": "excel-convert", "name": "Excel格式转换", "type": "backend"},
        {"id": "pdf-split", "name": "PDF拆分", "type": "backend"},
        {"id": "pdf-merge", "name": "PDF合并", "type": "backend"},
        {"id": "pdf-compress", "name": "PDF压缩", "type": "backend"},
    ]

    # 按 resource_type 分组聚合使用次数
    tool_usage_stmt = (
        select(DownloadLog.resource_type, func.count(DownloadLog.id))
        .where(DownloadLog.resource_type.like("tool_%"))
    )
    for f in time_filters:
        tool_usage_stmt = tool_usage_stmt.where(f)
    tool_usage_stmt = tool_usage_stmt.group_by(DownloadLog.resource_type)
    tool_usage_result = await db.execute(tool_usage_stmt)
    usage_map = {row[0]: row[1] for row in tool_usage_result.fetchall()}

    # 构建工具使用列表
    tool_usage_list = []
    total_tool_usage = 0
    for tool in TOOLS_LIST:
        if tool["type"] == "frontend":
            key = f"tool_frontend:{tool['id']}"
        else:
            key = f"tool_conversion:{tool['id']}"
        count = usage_map.get(key, 0)
        tool_usage_list.append({
            "name": tool["name"],
            "id": tool["id"],
            "type": tool["type"],
            "usage_count": count,
        })
        total_tool_usage += count

    # ---- 2. 软件下载统计 ----
    # 软件总数
    software_total_result = await db.execute(select(func.count(Software.id)))
    software_total = software_total_result.scalar() or 0

    # 软件下载排行（从 download_logs 聚合，支持时间范围筛选）
    software_download_stmt = (
        select(DownloadLog.resource_id, func.count(DownloadLog.id).label('cnt'))
        .where(DownloadLog.resource_type == "software")
    )
    for f in time_filters:
        software_download_stmt = software_download_stmt.where(f)
    software_download_stmt = software_download_stmt.group_by(DownloadLog.resource_id).order_by(func.count(DownloadLog.id).desc())
    software_download_result = await db.execute(software_download_stmt.limit(10))
    software_download_rows = software_download_result.fetchall()

    total_software_downloads = 0
    software_top = []
    software_ids = [row[0] for row in software_download_rows]

    if software_ids:
        software_names_result = await db.execute(
            select(Software.id, Software.name, Software.category)
            .where(Software.id.in_(software_ids))
        )
        name_map = {row[0]: {"name": row[1], "category": row[2]} for row in software_names_result.fetchall()}

        for sid, count in software_download_rows:
            total_software_downloads += count
            info = name_map.get(sid)
            if info:
                software_top.append({
                    "name": info["name"],
                    "download_count": count,
                    "category": info["category"],
                })

    # 全量下载总数（不受时间范围限制时，使用模型字段更快）
    if not start_date and not end_date:
        total_downloads_result = await db.execute(select(func.sum(Software.download_count)))
        total_software_downloads = total_downloads_result.scalar() or 0

    # ---- 3. 共享工具下载统计 ----
    # 审核通过数
    approved_result = await db.execute(
        select(func.count(SharedTool.id)).where(SharedTool.status == "approved")
    )
    total_approved = approved_result.scalar() or 0

    # 待审核数
    pending_result = await db.execute(
        select(func.count(SharedTool.id)).where(SharedTool.status == "pending")
    )
    total_pending = pending_result.scalar() or 0

    # 共享工具下载排行（从 download_logs 聚合）
    shared_download_stmt = (
        select(DownloadLog.resource_id, func.count(DownloadLog.id).label('cnt'))
        .where(DownloadLog.resource_type == "shared_tool")
    )
    for f in time_filters:
        shared_download_stmt = shared_download_stmt.where(f)
    shared_download_stmt = shared_download_stmt.group_by(DownloadLog.resource_id).order_by(func.count(DownloadLog.id).desc())
    shared_download_result = await db.execute(shared_download_stmt.limit(10))
    shared_download_rows = shared_download_result.fetchall()

    total_shared_downloads = 0
    shared_top = []
    shared_ids = [row[0] for row in shared_download_rows]

    if shared_ids:
        shared_names_result = await db.execute(
            select(SharedTool.id, SharedTool.name)
            .where(SharedTool.id.in_(shared_ids))
        )
        shared_name_map = {row[0]: row[1] for row in shared_names_result.fetchall()}

        for sid, count in shared_download_rows:
            total_shared_downloads += count
            name = shared_name_map.get(sid, "未知")
            shared_top.append({
                "name": name,
                "download_count": count,
            })

    # 全量下载总数（不受时间范围限制时）
    if not start_date and not end_date:
        total_shared_downloads_result = await db.execute(
            select(func.count(DownloadLog.id)).where(DownloadLog.resource_type == "shared_tool")
        )
        total_shared_downloads = total_shared_downloads_result.scalar() or 0

    # ---- 4. 用户统计（始终为当前快照，不受时间范围影响） ----
    user_total_result = await db.execute(select(func.count(User.id)))
    user_total = user_total_result.scalar() or 0

    user_active_result = await db.execute(
        select(func.count(User.id)).where(User.is_active.is_(True))
    )
    user_active = user_active_result.scalar() or 0

    user_admin_result = await db.execute(
        select(func.count(User.id)).where(User.is_admin.is_(True))
    )
    user_admin = user_admin_result.scalar() or 0

    # ---- 5. 近期活跃（始终返回，不受时间范围影响） ----
    # 使用中国时区 (UTC+8) 计算"今日/本周/本月"，与用户感知一致
    now_china = datetime.now(china_tz)
    today_start_china = now_china.replace(hour=0, minute=0, second=0, microsecond=0)
    # 转换为 UTC 用于数据库查询
    today_start = today_start_china.astimezone(timezone.utc)
    week_start = (today_start_china - timedelta(days=today_start_china.weekday())).astimezone(timezone.utc)
    month_start = today_start_china.replace(day=1).astimezone(timezone.utc)
    year_start = today_start_china.replace(month=1, day=1).astimezone(timezone.utc)

    today_count = await db.execute(
        select(func.count(DownloadLog.id)).where(DownloadLog.downloaded_at >= today_start)
    )
    week_count = await db.execute(
        select(func.count(DownloadLog.id)).where(DownloadLog.downloaded_at >= week_start)
    )
    month_count = await db.execute(
        select(func.count(DownloadLog.id)).where(DownloadLog.downloaded_at >= month_start)
    )
    year_count = await db.execute(
        select(func.count(DownloadLog.id)).where(DownloadLog.downloaded_at >= year_start)
    )

    return {
        "online_tools": {
            "total": len(TOOLS_LIST),
            "total_usage": total_tool_usage,
            "by_type": tool_usage_list,
        },
        "software": {
            "total": software_total,
            "total_downloads": total_software_downloads,
            "top_downloaded": software_top,
        },
        "shared_tools": {
            "total_approved": total_approved,
            "total_pending": total_pending,
            "total_downloads": total_shared_downloads,
            "top_downloaded": shared_top,
        },
        "users": {
            "total": user_total,
            "active": user_active,
            "admins": user_admin,
        },
        "recent_activity": {
            "today": today_count.scalar() or 0,
            "this_week": week_count.scalar() or 0,
            "this_month": month_count.scalar() or 0,
            "this_year": year_count.scalar() or 0,
        },
    }
