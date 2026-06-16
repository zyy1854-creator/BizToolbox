from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class AuditLog(Base):
    """管理员操作审计日志（轻量版）

    仅记录不可逆/高影响的管理员操作（删除/审核/权限变更/批量导入等），
    创建和更新操作可通过业务数据本身追溯，暂不记录以减少日志量。
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    username: Mapped[str] = mapped_column(String(100))       # 冗余存储，防用户删除后丢失
    action: Mapped[str] = mapped_column(String(20))          # create/update/delete/approve/reject/import/clear
    resource_type: Mapped[str] = mapped_column(String(30))   # user/software/shared_tool/category/compliance/bank_code
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 资源ID，批量操作可为空
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)          # 操作详情/变更描述
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv4/IPv6
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    __table_args__ = (
        Index('ix_audit_logs_resource', 'resource_type', 'resource_id'),
    )
