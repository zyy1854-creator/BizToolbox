"""add software_versions table for multi-platform support

Revision ID: 001_add_software_versions
Revises:
Create Date: 2026-05-26

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

revision: str = '001_add_software_versions'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建 software_versions 表
    op.create_table(
        'software_versions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('software_id', sa.Integer(), nullable=False),
        sa.Column('platform', sa.String(20), nullable=False),
        sa.Column('link_type', sa.String(20), nullable=False),
        sa.Column('download_url', sa.String(500), nullable=True),
        sa.Column('file_path', sa.String(255), nullable=True),
        sa.Column('file_size', sa.BigInteger(), nullable=True),
        sa.Column('download_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['software_id'], ['software.id'], ondelete='CASCADE'),
    )

    # 创建索引
    op.create_index('ix_software_versions_software_platform', 'software_versions', ['software_id', 'platform'])

    # 迁移现有数据：为每条 software 记录创建对应的 version 记录
    op.execute(text("""
        INSERT INTO software_versions
        (software_id, platform, link_type, download_url, file_path, file_size, download_count, created_at, updated_at)
        SELECT
            id,
            COALESCE(
                NULLIF(TRIM(SPLIT_PART(os_type, ',', 1)), ''),
                'Windows'
            ) as platform,
            link_type,
            download_url,
            file_path,
            file_size,
            download_count,
            created_at,
            updated_at
        FROM software
        WHERE file_path IS NOT NULL OR download_url IS NOT NULL
    """))


def downgrade() -> None:
    op.drop_index('ix_software_versions_software_platform', table_name='software_versions')
    op.drop_table('software_versions')
