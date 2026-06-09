#!/bin/bash
# ===========================================
# BizToolbox 一键更新脚本
# 使用方法: bash deploy/update.sh
# ===========================================

set -e

# 自动检测项目根目录（脚本所在目录的上级目录）
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> 拉取最新代码..."
cd $PROJECT_DIR

# 保存本地修改（如手动调整的配置文件）
if ! git diff --quiet 2>/dev/null; then
    echo "检测到本地修改，正在保存..."
    git stash push -m "auto-stash-$(date +%Y%m%d%H%M%S)"
    STASHED=true
else
    STASHED=false
fi

# 拉取最新代码
git fetch origin
git pull --ff-only origin main

# 恢复本地修改（如果有冲突会提示）
if [ "$STASHED" = true ]; then
    echo "恢复本地修改..."
    git stash pop || echo "⚠️ 本地修改有冲突，请手动处理"
fi

echo "==> 执行数据库迁移..."
cd $PROJECT_DIR/backend
source venv/bin/activate
alembic upgrade head

echo "==> 更新后端依赖..."
pip install -r requirements.txt -q --default-timeout=100

echo "==> 更新前端依赖并构建..."
cd $PROJECT_DIR/frontend
npm install --silent
npm run build

echo "==> 重启后端服务..."
sudo systemctl restart biztoolbox

echo ""
echo "✅ 更新完成！"
