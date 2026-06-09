#!/bin/bash
# ===========================================
# BizToolbox 数据恢复脚本
# 使用方法: bash scripts/restore.sh <备份日期>
# 示例: bash scripts/restore.sh 20240101_020000
# ===========================================

set -e

# 配置变量
PROJECT_DIR="${PROJECT_DIR:-/home/YOUR_USER/BizToolbox}"
BACKUP_DIR="${BACKUP_DIR:-/home/YOUR_USER/backups}"

# 检查参数
if [ -z "$1" ]; then
    echo "用法: bash restore.sh <备份日期时间>"
    echo "示例: bash restore.sh 20240101_020000"
    echo ""
    echo "可用的数据库备份:"
    if [ -d "$BACKUP_DIR" ]; then
        ls -lt "$BACKUP_DIR"/db_*.dump 2>/dev/null | awk '{print $NF}' | while read f; do
            basename "$f" | sed 's/db_//;s/.dump//'
        done
    else
        echo "  (备份目录不存在)"
    fi
    exit 1
fi

BACKUP_DATE=$1

DB_BACKUP="$BACKUP_DIR/db_$BACKUP_DATE.dump"
UPLOADS_BACKUP="$BACKUP_DIR/uploads_$BACKUP_DATE.tar.gz"
ENV_BACKUP="$BACKUP_DIR/env_$BACKUP_DATE"

# 检查备份文件是否存在
if [ ! -f "$DB_BACKUP" ]; then
    echo "错误: 数据库备份文件不存在: $DB_BACKUP"
    echo ""
    echo "可用的备份:"
    ls -lt "$BACKUP_DIR"/db_*.dump 2>/dev/null | head -n 5
    exit 1
fi

echo "=========================================="
echo "⚠️ 警告: 此操作将覆盖当前数据库和文件！"
echo "=========================================="
echo "备份日期: $BACKUP_DATE"
echo "数据库备份: $DB_BACKUP"
[ -f "$UPLOADS_BACKUP" ] && echo "文件备份: $UPLOADS_BACKUP"
[ -f "$ENV_BACKUP" ] && echo "配置备份: $ENV_BACKUP"
echo ""

read -p "确认恢复此备份? 输入 'yes' 继续: " confirm

if [ "$confirm" != "yes" ]; then
    echo "已取消"
    exit 0
fi

echo ""
echo "==> 开始恢复..."

# 1. 恢复数据库
echo "[1/3] 恢复数据库..."
# 先断开所有连接
sudo -u postgres psql -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='biztoolbox' AND pid <> pg_backend_pid();" 2>/dev/null || true

# 恢复数据库
pg_restore -U biztoolbox -d biztoolbox -c --if-exists "$DB_BACKUP" 2>&1 || {
    echo "⚠️ 数据库恢复可能有警告，请检查日志"
}

# 2. 恢复上传文件
if [ -f "$UPLOADS_BACKUP" ]; then
    echo "[2/3] 恢复上传文件..."
    # 备份当前文件（以防万一）
    if [ -d "$PROJECT_DIR/uploads" ] && [ "$(ls -A $PROJECT_DIR/uploads 2>/dev/null)" ]; then
        mv "$PROJECT_DIR/uploads" "$PROJECT_DIR/uploads.bak.$(date +%s)"
    fi
    tar -xzf "$UPLOADS_BACKUP" -C "$PROJECT_DIR"
    echo "✓ 上传文件已恢复"
else
    echo "[2/3] 无文件备份，跳过"
fi

# 3. 恢复环境配置（可选）
if [ -f "$ENV_BACKUP" ]; then
    echo "[3/3] 恢复环境配置..."
    cp "$ENV_BACKUP" "$PROJECT_DIR/backend/.env"
    echo "✓ 环境配置已恢复"
else
    echo "[3/3] 无配置备份，保留当前配置"
fi

# 4. 重启服务
echo ""
echo "==> 重启服务..."
sudo systemctl restart biztoolbox

echo ""
echo "=========================================="
echo "✅ 恢复完成！"
echo "=========================================="
echo "请检查服务状态: sudo systemctl status biztoolbox"
echo "请检查应用日志: sudo journalctl -u biztoolbox -f"
