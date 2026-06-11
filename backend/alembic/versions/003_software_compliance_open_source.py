"""software compliance is_open_source to enum

Revision ID: 003_software_compliance_open_source
Revises: 002_add_fulltext_search
Create Date: 2026-06-12

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '003_software_compliance_open_source'
down_revision: Union[str, None] = '002_add_fulltext_search'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 修改 software_compliance 表
    op.execute("""
        ALTER TABLE software_compliance
        ALTER COLUMN is_open_source TYPE VARCHAR(10)
        USING CASE WHEN is_open_source THEN 'yes' ELSE 'no' END
    """)

    # 2. 修改 software_compliance_applications 表
    op.execute("""
        ALTER TABLE software_compliance_applications
        ALTER COLUMN is_open_source TYPE VARCHAR(10)
        USING CASE WHEN is_open_source THEN 'yes' ELSE 'no' END
    """)

    # 3. 添加唯一约束（用于导入时判断重复）
    op.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_software_compliance_name_unique
        ON software_compliance (name)
    """)


def downgrade() -> None:
    # 删除唯一索引
    op.execute("DROP INDEX IF EXISTS idx_software_compliance_name_unique")

    # 恢复为 Boolean
    op.execute("""
        ALTER TABLE software_compliance_applications
        ALTER COLUMN is_open_source TYPE BOOLEAN
        USING CASE WHEN is_open_source = 'yes' THEN TRUE ELSE FALSE END
    """)

    op.execute("""
        ALTER TABLE software_compliance
        ALTER COLUMN is_open_source TYPE BOOLEAN
        USING CASE WHEN is_open_source = 'yes' THEN TRUE ELSE FALSE END
    """)
