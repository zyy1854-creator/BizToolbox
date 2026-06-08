import os
from sqlalchemy import String, Integer, BigInteger, Text, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from app.database import Base


class Software(Base):
    __tablename__ = "software"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50))
    os_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    link_type: Mapped[str] = mapped_column(String(20))
    download_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # 关联平台版本
    versions: Mapped[list["SoftwareVersion"]] = relationship(
        "SoftwareVersion", back_populates="software", cascade="all, delete-orphan", lazy="selectin"
    )


class SoftwareVersion(Base):
    __tablename__ = "software_versions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    software_id: Mapped[int] = mapped_column(ForeignKey("software.id", ondelete="CASCADE"), nullable=False)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)
    link_type: Mapped[str] = mapped_column(String(20), nullable=False)
    download_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # 关联软件主表
    software: Mapped["Software"] = relationship("Software", back_populates="versions")

    @property
    def file_name(self) -> str | None:
        """从 file_path 提取原始文件名"""
        if not self.file_path:
            return None
        # 文件名格式: {timestamp}_{uuid}_{original_name}
        parts = os.path.basename(self.file_path).split('_', 2)
        return parts[2] if len(parts) >= 3 else os.path.basename(self.file_path)

    __table_args__ = (
        Index('ix_software_versions_software_platform', 'software_id', 'platform'),
    )
