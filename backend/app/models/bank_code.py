from sqlalchemy import String, Index, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class BankCode(Base):
    """联行号数据表"""
    __tablename__ = "bank_codes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 核心字段
    bank_code: Mapped[str] = mapped_column(String(12), nullable=False, comment="联行号")
    bank_name: Mapped[str] = mapped_column(String(50), nullable=False, comment="银行名称")
    bank_code_short: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="银行编号")

    # 地址信息
    province: Mapped[str] = mapped_column(String(20), nullable=False, comment="省名")
    city: Mapped[str] = mapped_column(String(30), nullable=False, comment="市名")
    county: Mapped[str | None] = mapped_column(String(30), nullable=True, comment="县名")

    # 支行信息
    branch_name: Mapped[str] = mapped_column(String(100), nullable=False, comment="支行名称")
    region_code: Mapped[str | None] = mapped_column(String(10), nullable=True, comment="地区码")

    # 全文搜索向量（由触发器自动维护）
    search_vector: Mapped[str | None] = mapped_column(nullable=True, comment="全文搜索向量")

    # 元数据
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        # 联行号唯一索引（精确查询）
        Index('ix_bank_codes_code', 'bank_code', unique=True),

        # 银行名索引（按银行筛选）
        Index('ix_bank_codes_bank_name', 'bank_name'),

        # 地区联合索引（省+市筛选）
        Index('ix_bank_codes_region', 'province', 'city'),

        # 支行名索引（支持模糊查询）
        Index('ix_bank_codes_branch', 'branch_name'),
    )
