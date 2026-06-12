"""添加 username 和 software_compliance.name 唯一约束

Revision ID: 80289cad29b1
Revises: 003_open_source_enum
Create Date: 2026-06-12 18:25:43.938421
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '80289cad29b1'
down_revision: Union[str, None] = '003_open_source_enum'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 将 users.username 索引改为唯一索引
    op.drop_index('ix_users_username', table_name='users')
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    # 将 software_compliance.name 原有索引替换为唯一约束
    op.drop_index('idx_software_compliance_name_unique', table_name='software_compliance')
    op.create_unique_constraint('uq_software_compliance_name', 'software_compliance', ['name'])


def downgrade() -> None:
    op.drop_constraint('uq_software_compliance_name', 'software_compliance', type_='unique')
    op.create_index('idx_software_compliance_name_unique', 'software_compliance', ['name'], unique=True)
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.create_index('ix_users_username', 'users', ['username'], unique=False)
