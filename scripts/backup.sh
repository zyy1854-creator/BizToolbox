#!/bin/bash
# ===========================================
# BizToolbox 自动备份脚本
# 建议配置 cron 每天执行: 0 2 * * * /home/user/BizToolbox/scripts/backup.sh
# ===========================================

set -e

# 自动检测项目目录（脚本所在目录的上级目录）
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="${PROJECT_DIR:-$(dirname "$SCRIPT_DIR")}"
BACKUP_DIR="${BACKUP_DIR:-$(dirname "$PROJECT_DIR")/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

DATE=$(date +%Y%m%d_%H%M%S)

# 创建备份目录
mkdir -p "$BACKUP_DIR"

echo "==> 开始备份..."
echo "项目目录: $PROJECT_DIR"
echo "备份目录: $BACKUP_DIR"

# 1. 数据库备份
echo "[1/4] 备份数据库..."
# 从 .env 读取数据库密码，设置 PGPASSWORD 环境变量
if [ -f "$PROJECT_DIR/backend/.env" ]; then
    DB_PASSWORD=$(grep '^DATABASE_URL=' "$PROJECT_DIR/backend/.env" | sed 's|.*://[^:]*:\([^@]*\)@.*|\1|' | python3 -c "import sys, urllib.parse; print(urllib.parse.unquote(sys.stdin.read().strip()))" 2>/dev/null)
    if [ -n "$DB_PASSWORD" ]; then
        export PGPASSWORD="$DB_PASSWORD"
    fi
fi
pg_dump -h localhost -U biztoolbox -F c -f "$BACKUP_DIR/db_$DATE.dump" biztoolbox 2>/dev/null || {
    echo "⚠️ 数据库备份失败，请检查数据库连接或 .pgpass 配置"
    unset PGPASSWORD
    exit 1
}
unset PGPASSWORD

# 2. 上传文件备份
echo "[2/4] 备份上传文件..."
UPLOAD_DIR="$PROJECT_DIR/backend/uploads"
if [ -d "$UPLOAD_DIR" ]; then
    tar -czf "$BACKUP_DIR/uploads_$DATE.tar.gz" -C "$PROJECT_DIR/backend" uploads/
else
    echo "⚠️ uploads 目录不存在，跳过"
fi

# 3. 环境配置备份
echo "[3/4] 备份环境配置..."
if [ -f "$PROJECT_DIR/backend/.env" ]; then
    cp "$PROJECT_DIR/backend/.env" "$BACKUP_DIR/env_$DATE"
    chmod 600 "$BACKUP_DIR/env_$DATE"  # 保护敏感信息
else
    echo "⚠️ .env 文件不存在，跳过"
fi

# 4. 清理旧备份
echo "[4/4] 清理 $RETENTION_DAYS 天前的旧备份..."
find "$BACKUP_DIR" -name "db_*.dump" -mtime +$RETENTION_DAYS -delete 2>/dev/null || true
find "$BACKUP_DIR" -name "uploads_*.tar.gz" -mtime +$RETENTION_DAYS -delete 2>/dev/null || true
find "$BACKUP_DIR" -name "env_*" -mtime +$RETENTION_DAYS -delete 2>/dev/null || true

# 计算备份大小
BACKUP_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1 || echo "unknown")

echo ""
echo "=========================================="
echo "✅ 备份完成！"
echo "备份目录大小: $BACKUP_SIZE"
echo "备份位置: $BACKUP_DIR"
echo "=========================================="

# 列出最近的备份
echo ""
echo "最近的备份文件:"
ls -lht "$BACKUP_DIR" | head -n 5

# 可选：发送通知（钉钉/邮件）
# curl -X POST "钉钉webhook" -d "{\"msg\": \"BizToolbox 备份完成，大小: $BACKUP_SIZE\"}"
