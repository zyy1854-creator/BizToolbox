"""add fulltext search for bank_codes

Revision ID: 002_add_fulltext_search
Revises: 001_add_software_versions
Create Date: 2026-06-09

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text

revision: str = '002_add_fulltext_search'
down_revision: Union[str, None] = '001_add_software_versions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 检查 zhparser 扩展是否已安装
    conn = op.get_bind()
    result = conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'zhparser'"))
    if not result.fetchone():
        raise RuntimeError(
            "zhparser 扩展未安装。请先安装 zhparser 扩展：\n"
            "1. sudo apt install postgresql-server-dev-all build-essential\n"
            "2. git clone https://github.com/amutu/zhparser.git && cd zhparser\n"
            "3. SCRAM_SHA_256=on make && sudo make install\n"
            "4. sudo -u postgres psql -d biztoolbox -c \"CREATE EXTENSION zhparser;\"\n"
            "5. sudo -u postgres psql -d biztoolbox -c \"CREATE TEXT SEARCH CONFIGURATION zh (PARSER = zhparser);\"\n"
            "6. sudo -u postgres psql -d biztoolbox -c \"ALTER TEXT SEARCH CONFIGURATION zh ADD MAPPING FOR n,v,a,i,e,l WITH simple;\""
        )

    # 添加 search_vector 列（tsvector 类型）
    op.execute(text("ALTER TABLE bank_codes ADD COLUMN search_vector tsvector"))

    # 创建 GIN 索引
    op.execute(text("CREATE INDEX ix_bank_codes_search ON bank_codes USING GIN(search_vector)"))

    # 创建触发器函数
    op.execute(text("""
        CREATE OR REPLACE FUNCTION update_bank_code_search_vector() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector :=
                to_tsvector('zhparser', COALESCE(NEW.branch_name, '')) ||
                to_tsvector('zhparser', COALESCE(NEW.bank_name, ''));
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql
    """))

    # 创建触发器
    op.execute(text("""
        CREATE TRIGGER bank_code_search_vector_update
            BEFORE INSERT OR UPDATE ON bank_codes
            FOR EACH ROW EXECUTE FUNCTION update_bank_code_search_vector()
    """))

    # 为现有数据生成 search_vector
    op.execute(text("""
        UPDATE bank_codes
        SET search_vector =
            to_tsvector('zhparser', COALESCE(branch_name, '')) ||
            to_tsvector('zhparser', COALESCE(bank_name, ''))
        WHERE search_vector IS NULL
    """))


def downgrade() -> None:
    # 删除触发器
    op.execute(text("DROP TRIGGER IF EXISTS bank_code_search_vector_update ON bank_codes"))

    # 删除触发器函数
    op.execute(text("DROP FUNCTION IF EXISTS update_bank_code_search_vector()"))

    # 删除索引
    op.execute(text("DROP INDEX IF EXISTS ix_bank_codes_search"))

    # 删除列
    op.drop_column('bank_codes', 'search_vector')
