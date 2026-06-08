#!/bin/bash
# ===========================================
# BizToolbox 一键更新脚本
# 使用方法: bash deploy/update.sh
# ===========================================

set -e

PROJECT_DIR="/home/YOUR_USER/BizToolbox"

echo "==> 拉取最新代码..."
cd $PROJECT_DIR
git fetch origin
git reset --hard origin/main

echo "==> 更新后端依赖..."
cd $PROJECT_DIR/backend
source venv/bin/activate
pip install -r requirements.txt -q --default-timeout=100

echo "==> 更新前端依赖并构建..."
cd $PROJECT_DIR/frontend
npm install --silent
npm run build

echo "==> 重启后端服务..."
sudo systemctl restart biztoolbox

echo ""
echo "✅ 更新完成！"
echo "访问: http://YOUR_SERVER_IP"
