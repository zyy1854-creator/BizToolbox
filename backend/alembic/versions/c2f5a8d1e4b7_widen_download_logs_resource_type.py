"""widen download_logs.resource_type to String(50)

Revision ID: c2f5a8d1e4b7
Revises: b1a4f2c8d9e3
Create Date: 2026-06-16 22:00:00.000000

将 download_logs.resource_type 从 String(20) 扩大到 String(50)，
以支持工具使用统计的新格式（如 tool_conversion:pdf-to-word）。
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'c2f5a8d1e4b7'
down_revision: Union[str, None] = 'b1a4f2c8d9e3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        'download_logs',
        'resource_type',
        existing_type=sa.String(length=20),
        type_=sa.String(length=50),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        'download_logs',
        'resource_type',
        existing_type=sa.String(length=50),
        type_=sa.String(length=20),
        existing_nullable=False,
    )
