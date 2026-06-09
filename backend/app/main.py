import os
import secrets
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from app.config import get_settings
from app.database import init_db, async_session
from app.services.storage import ensure_upload_dirs
from app.services.cloud_ocr import close_http_client
from app.api import auth, tools, software, shared_tools, categories, users, software_compliance, bank_codes
from app.models.user import User
from app.utils.security import hash_password

logger = logging.getLogger(__name__)
settings = get_settings()


async def periodic_cleanup():
    """定时清理任务：每10分钟执行一次"""
    while True:
        await asyncio.sleep(600)  # 10分钟
        try:
            from app.services.download_service import cleanup_expired_tokens
            from app.services.task_manager import task_manager
            from app.models.user import User
            from datetime import datetime, timezone, timedelta
            from sqlalchemy import update, or_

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
                now = datetime.now(timezone.utc)
                inactive_cutoff = now - timedelta(days=settings.user_inactive_days)
                # 从未登录的用户，需要 created_at 超过 7 天才停用
                created_cutoff = now - timedelta(days=7)

                result = await session.execute(
                    update(User)
                    .where(User.is_admin.is_(False))
                    .where(User.is_active.is_(True))
                    .where(
                        or_(
                            # 有登录记录但长期未登录
                            User.last_login_at < inactive_cutoff,
                            # 从未登录且创建时间超过 7 天
                            User.last_login_at.is_(None) & (User.created_at < created_cutoff)
                        )
                    )
                    .values(is_active=False)
                    .returning(User.id)
                    .limit(settings.user_cleanup_batch_size)
                )
                deactivated_ids = result.fetchall()
                await session.commit()
                if deactivated_ids:
                    logger.info(f"已自动停用 {len(deactivated_ids)} 个长期未登录用户")

            logger.info("已完成定时清理：过期 token、旧任务和停用长期未登录用户")
        except Exception as e:
            logger.error(f"清理任务失败: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    if not settings.secret_key:
        raise RuntimeError("SECRET_KEY 未配置，请在 .env 文件中设置")
    if len(settings.secret_key) < 32:
        raise RuntimeError("SECRET_KEY 长度不足，至少需要 32 个字符")
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL 未配置，请在 .env 文件中设置")

    await init_db()
    ensure_upload_dirs()
    await create_admin_user()

    # 启动后台清理任务
    cleanup_task = asyncio.create_task(periodic_cleanup())
    logger.info("已启动后台清理任务")

    yield

    # 关闭时
    cleanup_task.cancel()
    await close_http_client()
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
    return response


app.include_router(auth.router)
app.include_router(tools.router)
app.include_router(software.router)
app.include_router(shared_tools.router)
app.include_router(categories.router)
app.include_router(users.router)
app.include_router(software_compliance.router)
app.include_router(bank_codes.router)


async def create_admin_user():
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == "admin"))
        if result.scalar_one_or_none() is None:
            # 从环境变量获取初始管理员密码
            initial_password = os.environ.get("INITIAL_ADMIN_PASSWORD")
            if not initial_password:
                # 首次启动时生成随机密码
                initial_password = secrets.token_urlsafe(12)
                logger.warning("==================================================")
                logger.warning(f"⚠️ 生成的管理员密码: {initial_password}")
                logger.warning("请立即登录并修改密码，或设置 INITIAL_ADMIN_PASSWORD 环境变量")
                logger.warning("==================================================")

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
    """健康检查端点（不返回敏感配置信息）"""
    health = {"status": "ok", "name": settings.app_name}

    # 检查数据库连接
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        health["database"] = "connected"
    except Exception:
        health["status"] = "degraded"
        health["database"] = "error"

    return health
