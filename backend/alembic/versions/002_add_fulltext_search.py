"""add pg_trgm index for bank_codes fuzzy search

Revision ID: 002_add_fulltext_search
Revises: 001_add_software_versions
Create Date: 2026-06-09

"""
from typing import Sequence, Union
from alembic import op
from sqlalchemy import text

revision: str = '002_add_fulltext_search'
down_revision: Union[str, None] = '001_add_software_versions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 检查 pg_trgm 扩展是否已安装
    conn = op.get_bind()
    result = conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'pg_trgm'"))
    if not result.fetchone():
        raise RuntimeError(
            "pg_trgm 扩展未安装。请先安装：\n"
            "1. sudo apt install -y postgresql-contrib-14\n"
            "2. sudo -u postgres psql -d biztoolbox -c \"CREATE EXTENSION pg_trgm;\""
        )

    # 创建 GIN 索引用于 branch_name 模糊搜索
    op.execute(text(
        "CREATE INDEX ix_bank_codes_branch_trgm ON bank_codes "
        "USING GIN (branch_name gin_trgm_ops)"
    ))

    # 创建 GIN 索引用于 bank_name 模糊搜索
    op.execute(text(
        "CREATE INDEX ix_bank_codes_bank_trgm ON bank_codes "
        "USING GIN (bank_name gin_trgm_ops)"
    ))


def downgrade() -> None:
    # 删除索引
    op.execute(text("DROP INDEX IF EXISTS ix_bank_codes_branch_trgm"))
    op.execute(text("DROP INDEX IF EXISTS ix_bank_codes_bank_trgm"))
