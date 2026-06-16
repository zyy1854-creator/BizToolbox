"""add download_logs indexes and audit_logs table

Revision ID: b1a4f2c8d9e3
Revises: 80289cad29b1
Create Date: 2026-06-16 10:00:00.000000

为 download_logs 表添加 3 个查询索引；
新建 audit_logs 表用于管理员操作审计。
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'b1a4f2c8d9e3'
down_revision: Union[str, None] = '80289cad29b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ----- download_logs 表添加索引 -----
    op.create_index(
        op.f('ix_download_logs_user_id'),
        'download_logs',
        ['user_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_download_logs_downloaded_at'),
        'download_logs',
        ['downloaded_at'],
        unique=False,
    )
    op.create_index(
        'ix_download_logs_resource',
        'download_logs',
        ['resource_type', 'resource_id'],
        unique=False,
    )

    # ----- 新建 audit_logs 表 -----
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=100), nullable=False),
        sa.Column('action', sa.String(length=20), nullable=False),
        sa.Column('resource_type', sa.String(length=30), nullable=False),
        sa.Column('resource_id', sa.Integer(), nullable=True),
        sa.Column('detail', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text('now()'),
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_audit_logs_user_id'),
        'audit_logs',
        ['user_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_audit_logs_created_at'),
        'audit_logs',
        ['created_at'],
        unique=False,
    )
    op.create_index(
        'ix_audit_logs_resource',
        'audit_logs',
        ['resource_type', 'resource_id'],
        unique=False,
    )


def downgrade() -> None:
    # ----- 删除 audit_logs 表 -----
    op.drop_index('ix_audit_logs_resource', table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_created_at'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_user_id'), table_name='audit_logs')
    op.drop_table('audit_logs')

    # ----- 删除 download_logs 索引 -----
    op.drop_index('ix_download_logs_resource', table_name='download_logs')
    op.drop_index(op.f('ix_download_logs_downloaded_at'), table_name='download_logs')
    op.drop_index(op.f('ix_download_logs_user_id'), table_name='download_logs')
