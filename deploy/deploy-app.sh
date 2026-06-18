#!/bin/bash
# ===========================================
# BizToolbox 应用部署脚本
# 在服务器上执行: bash deploy-app.sh
# ===========================================

set -e

# 配置变量（根据实际情况修改）
DEPLOY_USER="YOUR_DEPLOY_USER"                      # 部署用户
PROJECT_DIR="/home/YOUR_DEPLOY_USER/BizToolbox"     # 项目路径
SERVER_IP="your-server-ip"                          # 服务器IP或域名

echo "==========================================="
echo "BizToolbox 应用部署"
echo "==========================================="

cd $PROJECT_DIR

# 1. 复制环境配置（如果不存在）
if [ ! -f backend/.env ]; then
    echo "[1/6] 创建环境配置..."
    cp deploy/.env.production.example backend/.env
    echo "请编辑 backend/.env 填入实际配置！"
else
    echo "[1/6] 环境配置已存在，跳过"
fi

# 2. 安装后端依赖
echo "[2/6] 安装后端依赖..."
cd $PROJECT_DIR/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 3. 创建上传目录
echo "[3/6] 创建上传目录..."
mkdir -p uploads/{software,shared-tools/pending,shared-tools/published,temp}

# 4. 安装前端依赖并构建
echo "[4/6] 构建前端..."
cd $PROJECT_DIR/frontend
npm install
npm run build

# 5. 配置 Nginx
echo "[5/6] 配置 Nginx..."
# 生成自签名证书
sudo mkdir -p /etc/nginx/ssl
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/ssl/server.key \
    -out /etc/nginx/ssl/server.crt \
    -subj "/CN=$SERVER_IP" 2>/dev/null || true

# 替换配置中的占位符
sed -i "s|your-server-ip_OR_DOMAIN|$SERVER_IP|g" $PROJECT_DIR/deploy/nginx.conf
sed -i "s|/home/YOUR_DEPLOY_USER/BizToolbox|$PROJECT_DIR|g" $PROJECT_DIR/deploy/nginx.conf

sudo cp $PROJECT_DIR/deploy/nginx.conf /etc/nginx/sites-available/biztoolbox
sudo ln -sf /etc/nginx/sites-available/biztoolbox /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# 6. 配置后端服务
echo "[6/6] 配置后端服务..."
# 替换 service 文件中的占位符
sed -i "s|YOUR_DEPLOY_USER|$DEPLOY_USER|g" $PROJECT_DIR/deploy/biztoolbox.service
sed -i "s|/home/YOUR_DEPLOY_USER/BizToolbox|$PROJECT_DIR|g" $PROJECT_DIR/deploy/biztoolbox.service

sudo cp $PROJECT_DIR/deploy/biztoolbox.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start biztoolbox
sudo systemctl enable biztoolbox

echo "==========================================="
echo "部署完成！"
echo "访问: https://$SERVER_IP"
echo "==========================================="
echo "请确保已配置 backend/.env 文件"
echo "==========================================="

# 显示服务状态
sudo systemctl status biztoolbox --no-pager
