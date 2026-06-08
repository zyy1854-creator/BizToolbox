# ===========================================
# BizToolbox 服务器环境初始化脚本
# 适用系统: Ubuntu 22.04 LTS
# ===========================================

# 配置变量（根据实际情况修改）
DB_PASSWORD="YOUR_DB_PASSWORD"    # 数据库密码，请设置强密码

# 1. 更新系统
echo "[1/5] 更新系统..."
sudo apt update && sudo apt upgrade -y

# 2. 安装 Node.js 20
echo "[2/5] 安装 Node.js..."
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# 3. 安装其他依赖
echo "[3/5] 安装系统依赖..."
sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx \
    libreoffice-core libreoffice-writer fonts-wqy-zenhei fonts-wqy-microhei

# 4. 启动 PostgreSQL
echo "[4/5] 配置 PostgreSQL..."
sudo systemctl start postgresql
sudo systemctl enable postgresql

# 5. 创建数据库
echo "[5/5] 创建数据库..."
sudo -u postgres psql -c "CREATE USER biztoolbox WITH PASSWORD '$DB_PASSWORD';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE biztoolbox OWNER biztoolbox;" 2>/dev/null || true

echo "==========================================="
echo "基础环境安装完成！"
echo "数据库配置完成"
echo "==========================================="
