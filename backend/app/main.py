import os
import secrets
import asyncio
import logging
import shutil
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy import select, text

# 初始化日志（必须在其他导入之前）
from app.logging_config import setup_logging
setup_logging()

from app.config import get_settings
from app.database import init_db, async_session
from app.services.storage import ensure_upload_dirs
from app.services.cloud_ocr import close_http_client as close_ocr_client
from app.services.dingtalk import close_http_client as close_dingtalk_client
from app.api import auth, tools, software, shared_tools, categories, users, software_compliance, bank_codes, stats
from app.models.user import User
from app.utils.security import hash_password

logger = logging.getLogger(__name__)
settings = get_settings()

# Sentry 集成（可选）
if settings.sentry_dsn:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            integrations=[FastApiIntegration()],
            traces_sample_rate=0.1,
            environment="production",
        )
        logger.info("Sentry 已启用")
    except ImportError:
        logger.warning("sentry-sdk 未安装，跳过 Sentry 集成")


async def periodic_cleanup():
    """定时清理任务：每10分钟执行一次"""
    while True:
        await asyncio.sleep(600)  # 10分钟
        try:
            from app.services.download_service import cleanup_expired_tokens
            from app.services.task_manager import task_manager
            from app.models.user import User
            from app.models.audit_log import AuditLog
            from datetime import datetime, timezone, timedelta
            from sqlalchemy import update, or_, delete, select

            now = datetime.now(timezone.utc)

            cleanup_expired_tokens()
            task_manager.cleanup_old_tasks(max_age_hours=24)

            # 清理超过 24 小时的临时文件
            temp_dir = os.path.join(settings.upload_dir, "temp")
            if os.path.exists(temp_dir):
                cutoff = now - timedelta(hours=24)
                for filename in os.listdir(temp_dir):
                    filepath = os.path.join(temp_dir, filename)
                    if os.path.isfile(filepath):
                        try:
                            file_mtime = datetime.fromtimestamp(os.path.getmtime(filepath), tz=timezone.utc)
                            if file_mtime < cutoff:
                                os.remove(filepath)
                        except OSError:
                            pass

            # 自动停用长期未登录的非管理员用户
            async with async_session() as session:
                inactive_cutoff = now - timedelta(days=settings.user_inactive_days)
                # 从未登录的用户，需要 created_at 超过 7 天才停用
                created_cutoff = now - timedelta(days=7)

                # 先查出要停用的用户 ID（分批）
                sub_result = await session.execute(
                    select(User.id)
                    .where(User.is_admin.is_(False))
                    .where(User.is_active.is_(True))
                    .where(
                        or_(
                            User.last_login_at < inactive_cutoff,
                            User.last_login_at.is_(None) & (User.created_at < created_cutoff)
                        )
                    )
                    .limit(settings.user_cleanup_batch_size)
                )
                user_ids = [row[0] for row in sub_result.fetchall()]

                if user_ids:
                    await session.execute(
                        update(User)
                        .where(User.id.in_(user_ids))
                        .values(is_active=False)
                    )
                    await session.commit()
                    logger.info(f"已自动停用 {len(user_ids)} 个长期未登录用户")

                # 清理 90 天前的审计日志（分批删除，避免长锁表）
                audit_cutoff = now - timedelta(days=90)
                audit_batch_size = 1000
                total_deleted = 0
                while True:
                    # PostgreSQL 不支持 DELETE ... LIMIT，使用子查询
                    audit_result = await session.execute(
                        delete(AuditLog)
                        .where(AuditLog.id.in_(
                            select(AuditLog.id)
                            .where(AuditLog.created_at < audit_cutoff)
                            .limit(audit_batch_size)
                        ))
                    )
                    if audit_result.rowcount == 0:
                        break
                    total_deleted += audit_result.rowcount
                    await session.commit()
                if total_deleted > 0:
                    logger.info(f"已清理 {total_deleted} 条过期审计日志（>90天）")

            logger.info("已完成定时清理：过期 token、旧任务、停用长期未登录用户和过期审计日志")
        except Exception as e:
            logger.error(f"清理任务失败: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    await init_db()
    ensure_upload_dirs()
    await create_admin_user()

    # 启动后台清理任务
    cleanup_task = asyncio.create_task(periodic_cleanup())
    logger.info("已启动后台清理任务")

    yield

    # 关闭时
    cleanup_task.cancel()
    await close_ocr_client()
    await close_dingtalk_client()
    logger.info("已停止后台服务")


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    # 添加 CSP 响应头
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self' data:;"
    )
    return response


# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"}
    )


app.include_router(auth.router)
app.include_router(tools.router)
app.include_router(software.router)
app.include_router(shared_tools.router)
app.include_router(categories.router)
app.include_router(users.router)
app.include_router(software_compliance.router)
app.include_router(bank_codes.router)
app.include_router(stats.router)


async def create_admin_user():
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == "admin"))
        if result.scalar_one_or_none() is None:
            # 从环境变量获取初始管理员密码
            initial_password = os.environ.get("INITIAL_ADMIN_PASSWORD")
            if not initial_password:
                # 首次启动时生成随机密码
                initial_password = secrets.token_urlsafe(16)
                # 将密码写入文件而非打印到日志
                password_file = os.path.join(os.path.expanduser("~"), ".biztoolbox_admin_password")
                try:
                    with open(password_file, "w") as f:
                        f.write(initial_password)
                    os.chmod(password_file, 0o600)  # 仅所有者可读
                    logger.warning(f"⚠️ 已生成管理员密码，请查看文件: {password_file}")
                    logger.warning("请立即登录并修改密码，或设置 INITIAL_ADMIN_PASSWORD 环境变量")
                except Exception as e:
                    logger.error(f"无法写入密码文件: {e}")
                    logger.warning("请设置 INITIAL_ADMIN_PASSWORD 环境变量")

            admin = User(
                username="admin",
                hashed_password=hash_password(initial_password),
                is_admin=True,
            )
            session.add(admin)
            await session.commit()
            logger.info("已创建默认管理员账号: admin")


@app.get("/api/health")
async def health_check():
    """增强版健康检查端点"""
    health = {
        "status": "ok",
        "name": settings.app_name,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    # 检查数据库连接
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        health["database"] = "connected"
    except Exception as e:
        health["status"] = "degraded"
        health["database"] = "disconnected"
        logger.error(f"数据库健康检查失败: {e}")

    # 检查磁盘空间
    try:
        upload_dir = settings.upload_dir
        if os.path.exists(upload_dir):
            disk = shutil.disk_usage(upload_dir)
            disk_percent = disk.used / disk.total * 100
            health["disk"] = {
                "used_gb": round(disk.used / 1024**3, 2),
                "total_gb": round(disk.total / 1024**3, 2),
                "percent": round(disk_percent, 1)
            }
            if disk_percent > 90:
                health["status"] = "degraded"
                health["disk_warning"] = "磁盘空间不足 10%"
        else:
            health["disk"] = "upload_dir not found"
    except Exception as e:
        health["disk"] = "error"
        logger.error(f"磁盘健康检查失败: {e}")

    return health


@app.get("/api/config")
async def get_app_config():
    """获取前端配置"""
    return {
        "app_name": settings.app_name,
    }
