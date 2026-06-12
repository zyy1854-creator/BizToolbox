from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class SoftwareCompliance(Base):
    """软件合规清单表"""
    __tablename__ = "software_compliance"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)  # 软件名称
    version: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 版本
    publisher: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 发行者
    is_open_source: Mapped[str] = mapped_column(String(10), default="unknown")  # 是否开源: yes/no/unknown
    country: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 厂商国籍
    usage: Mapped[str | None] = mapped_column(Text, nullable=True)  # 软件用途
    usage_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件使用性质
    category: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件分类
    alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)  # 可替代软件
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)  # 备注
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )


class SoftwareComplianceApplication(Base):
    """软件合规申请表"""
    __tablename__ = "software_compliance_applications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    software_name: Mapped[str] = mapped_column(String(200))
    version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 发行者
    is_open_source: Mapped[str] = mapped_column(String(10), default="unknown")  # 是否开源: yes/no/unknown
    country: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 厂商国籍
    usage: Mapped[str | None] = mapped_column(Text, nullable=True)  # 软件用途
    usage_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件使用性质
    category: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件分类
    alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)  # 可替代软件
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)  # 备注
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)  # 申请原因
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, approved, rejected
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
