"""审计日志工具函数

设计原则：
- 与业务事务一起提交（不单独 commit），保持数据一致性
- 写入失败不影响业务操作（catch all exceptions, log only）
- 仅记录管理员关键操作，由各 API 端点显式调用
"""
import logging
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.models.user import User

logger = logging.getLogger(__name__)


def get_client_ip(request: Request) -> str | None:
    """获取客户端真实 IP（支持反向代理）

    安全策略：
    - 优先取 X-Forwarded-For 最右值（最靠近代理，最难伪造）
    - 回退到 X-Real-IP
    - 最后使用直连 IP

    注意：需在 Nginx 中配置：
      proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
      proxy_set_header X-Real-IP $remote_addr;
    """
    # 1. 尝试 X-Forwarded-For（取最右边的非空值）
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        ips = [ip.strip() for ip in forwarded.split(",") if ip.strip()]
        if ips:
            return ips[-1]  # 最右值是代理追加的，最难伪造

    # 2. 回退到 X-Real-IP
    real_ip = request.headers.get("X-Real-IP", "")
    if real_ip.strip():
        return real_ip.strip()

    # 3. 最后使用直连 IP
    return request.client.host if request.client else None


async def log_audit(
    db: AsyncSession,
    user: User,
    action: str,
    resource_type: str,
    resource_id: int | None = None,
    detail: str | None = None,
    request: Request | None = None,
) -> None:
    """记录审计日志（轻量版，失败不影响业务）

    参数:
        db: 数据库会话（共享业务事务，由调用方 commit）
        user: 操作的管理员
        action: 操作类型 - create/update/delete/approve/reject/import/clear
        resource_type: 资源类型 - user/software/shared_tool/category/compliance/bank_code
        resource_id: 资源 ID（批量操作可为空）
        detail: 操作详情/变更描述
        request: FastAPI Request 对象（用于提取客户端 IP）

    使用示例:
        await log_audit(
            db=db, user=admin_user, action="delete", resource_type="software",
            resource_id=software_id, detail=f"删除软件：{software.name}",
            request=request,
        )
    """
    try:
        log = AuditLog(
            user_id=user.id,
            username=user.username,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail,
            ip_address=get_client_ip(request) if request else None,
        )
        db.add(log)
        # 不单独 commit，由调用方的业务事务一起提交
    except Exception as e:
        # 审计日志写入失败不影响业务操作
        logger.error(f"审计日志记录失败: {e}", exc_info=True)
