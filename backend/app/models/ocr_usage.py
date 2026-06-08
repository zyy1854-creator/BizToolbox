"""OCR 使用额度记录模型"""
from sqlalchemy import String, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class OCRUsage(Base):
    """云端 OCR 使用统计"""
    __tablename__ = "ocr_usage"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(20), index=True)  # "baidu" or "tencent"
    month: Mapped[str] = mapped_column(String(7), index=True)      # "2024-01"
    count: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
