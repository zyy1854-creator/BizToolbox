# BizToolbox 运维部署手册

> 本手册面向运维人员，用于在全新服务器上部署 BizToolbox 系统。

---

## 一、服务器要求

| 配置项 | 最低配置 | 推荐配置 |
|--------|----------|----------|
| CPU | 2核 | 2核 |
| 内存 | 2GB | 4GB |
| 硬盘 | 40GB | 50GB SSD |
| 系统 | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| 网络 | 公网IP，开放 80/443 端口 | 公网IP，开放 80/443 端口 |

**说明**：2GB 内存可运行但需禁用本地 OCR 功能，推荐 4GB 保证所有功能正常。

---

## 二、部署前准备

### 2.1 需要提供的信息

请向项目负责人获取以下信息：

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `DINGTALK_APP_KEY` | 钉钉应用 AppKey | `dingxxxxx` |
| `DINGTALK_APP_SECRET` | 钉钉应用 AppSecret | `xxx-secret` |
| `INITIAL_ADMIN_DINGTALK_ID` | 初始管理员钉钉 openId | `abc123xxx` |
| 服务器域名或IP | 用于配置回调地址 | `tools.company.com` 或 `1.2.3.4` |

### 2.2 项目文件上传

将项目代码上传到服务器，推荐路径：

```
/home/{用户名}/BizToolbox/
```

上传方式任选：
- SCP: `scp -r BizToolbox user@server:/home/user/`
- Rsync: `rsync -avz BizToolbox user@server:/home/user/`
- Git: 在服务器上 `git clone`

---

## 三、一键部署脚本

### 3.1 创建部署脚本

在服务器上创建 `/root/deploy-biztoolbox.sh`：

```bash
#!/bin/bash
# ===========================================
# BizToolbox 一键部署脚本
# 使用方法: sudo bash /root/deploy-biztoolbox.sh
# ===========================================

set -e

# 配置变量（根据实际情况修改）
DEPLOY_USER="YOUR_DEPLOY_USER"   # 部署用户
PROJECT_DIR="/home/YOUR_DEPLOY_USER/BizToolbox"  # 项目路径
SERVER_IP="YOUR_SERVER_IP"       # 服务器IP或域名
DB_PASSWORD="YOUR_DB_PASSWORD"    # 数据库密码（请设置强密码）

echo "==========================================="
echo "BizToolbox 部署脚本"
echo "==========================================="

# 1. 更新系统
echo "[1/8] 更新系统..."
apt update && apt upgrade -y

# 2. 安装 Node.js 20
echo "[2/8] 安装 Node.js..."
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt install -y nodejs

# 3. 安装系统依赖
echo "[3/8] 安装系统依赖..."
apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx \
    libreoffice-core libreoffice-writer fonts-wqy-zenhei fonts-wqy-microhei

# 4. 配置 PostgreSQL
echo "[4/8] 配置数据库..."
systemctl start postgresql
systemctl enable postgresql
sudo -u postgres psql -c "CREATE USER biztoolbox WITH PASSWORD 'YOUR_DB_PASSWORD';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE biztoolbox OWNER biztoolbox;" 2>/dev/null || true

# 5. 安装后端依赖
echo "[5/8] 安装后端依赖..."
cd $PROJECT_DIR/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 创建上传目录
mkdir -p uploads/{software,shared-tools/pending,shared-tools/published,temp}

# 6. 构建前端
echo "[6/8] 构建前端..."
cd $PROJECT_DIR/frontend
npm install
npm run build

# 7. 配置 Nginx
echo "[7/8] 配置 Nginx..."
# 生成自签名证书
mkdir -p /etc/nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/nginx/ssl/server.key \
    -out /etc/nginx/ssl/server.crt \
    -subj "/CN=$SERVER_IP" 2>/dev/null

# 更新 Nginx 配置中的路径
sed -i "s|/home/YOUR_DEPLOY_USER/BizToolbox|$PROJECT_DIR|g" $PROJECT_DIR/deploy/nginx.conf
sed -i "s|YOUR_SERVER_IP|$SERVER_IP|g" $PROJECT_DIR/deploy/nginx.conf

cp $PROJECT_DIR/deploy/nginx.conf /etc/nginx/sites-available/biztoolbox
ln -sf /etc/nginx/sites-available/biztoolbox /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

# 8. 配置后端服务
echo "[8/8] 配置后端服务..."
# 更新 service 文件中的路径
sed -i "s|/home/YOUR_DEPLOY_USER/BizToolbox|$PROJECT_DIR|g" $PROJECT_DIR/deploy/biztoolbox.service
sed -i "s|YOUR_DEPLOY_USER|$DEPLOY_USER|g" $PROJECT_DIR/deploy/biztoolbox.service

cp $PROJECT_DIR/deploy/biztoolbox.service /etc/systemd/system/
systemctl daemon-reload
systemctl start biztoolbox
systemctl enable biztoolbox

echo "==========================================="
echo "部署完成!"
echo "==========================================="
echo "访问地址: https://$SERVER_IP"
echo "后端状态: systemctl status biztoolbox"
echo "后端日志: journalctl -u biztoolbox -f"
echo ""
echo "请确保已配置 backend/.env 文件!"
echo "==========================================="
```

### 3.2 执行部署

```bash
# 1. 编辑脚本，修改配置变量
nano /root/deploy-biztoolbox.sh

# 2. 添加执行权限
chmod +x /root/deploy-biztoolbox.sh

# 3. 执行部署
sudo bash /root/deploy-biztoolbox.sh
```

---

## 四、配置环境变量

部署完成后，配置 `backend/.env` 文件：

```bash
cd /home/YOUR_DEPLOY_USER/BizToolbox/backend
nano .env
```

填入以下内容（根据实际情况修改）：

```env
# 前端地址
FRONTEND_URL=https://YOUR_SERVER_IP

# 数据库连接
DATABASE_URL=postgresql+asyncpg://biztoolbox:YOUR_DB_PASSWORD@localhost:5432/biztoolbox

# JWT密钥（必须生成新的）
SECRET_KEY=使用下面的命令生成

# 钉钉配置
DINGTALK_APP_KEY=向项目负责人获取
DINGTALK_APP_SECRET=向项目负责人获取
DINGTALK_REDIRECT_URI=https://YOUR_SERVER_IP/api/auth/callback

# 文件存储
UPLOAD_DIR=./uploads

# 初始管理员钉钉ID
INITIAL_ADMIN_DINGTALK_ID=向项目负责人获取

# OCR配置（可选，不配置则只使用本地OCR）
BAIDU_OCR_API_KEY=
BAIDU_OCR_SECRET_KEY=
TENCENT_OCR_SECRET_ID=
TENCENT_OCR_SECRET_KEY=
```

**生成 SECRET_KEY**：

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

**配置完成后重启服务**：

```bash
sudo systemctl restart biztoolbox
```

---

## 五、钉钉回调配置

部署完成后，需要在钉钉开放平台配置回调地址：

1. 登录 [钉钉开放平台](https://open-dev.dingtalk.com/)
2. 进入应用 → 登录与分享
3. 添加回调域名：`YOUR_SERVER_IP` 或域名
4. 回调URL：`https://YOUR_SERVER_IP/api/auth/callback`

---

## 六、验证部署

### 6.1 服务状态检查

```bash
# 检查后端服务
sudo systemctl status biztoolbox

# 检查数据库连接
curl http://localhost:8000/api/health
```

预期返回：

```json
{"status": "ok", "name": "BizToolbox", "checks": {"database": "ok", "dingtalk": "configured"}}
```

### 6.2 浏览器访问

访问 `https://YOUR_SERVER_IP`，应看到登录页面。

首次登录使用钉钉扫码，账号将自动设为管理员。

---

## 七、常用运维命令

```bash
# 查看后端日志
sudo journalctl -u biztoolbox -f

# 重启后端
sudo systemctl restart biztoolbox

# 查看后端状态
sudo systemctl status biztoolbox

# 重载 Nginx
sudo systemctl reload nginx

# 查看磁盘使用
df -h

# 查看数据库连接
sudo -u postgres psql -c "SELECT count(*) FROM pg_stat_activity;"
```

---

## 八、更新部署

当项目有更新时，执行以下命令：

```bash
cd /home/YOUR_DEPLOY_USER/BizToolbox

# 拉取最新代码（如果使用 Git）
git pull

# 更新后端依赖
cd backend
source venv/bin/activate
pip install -r requirements.txt

# 重新构建前端
cd ../frontend
npm install
npm run build

# 重启服务
sudo systemctl restart biztoolbox
```

---

## 九、故障排查

| 问题 | 排查步骤 |
|------|----------|
| 后端启动失败 | `journalctl -u biztoolbox -n 50` 查看错误日志 |
| 数据库连接失败 | 检查 `.env` 中 `DATABASE_URL` 配置 |
| 钉钉登录失败 | 检查钉钉回调地址是否与 `.env` 中一致 |
| 502 Bad Gateway | `systemctl status biztoolbox` 检查后端是否运行 |
| 前端白屏 | 检查 Nginx root 路径是否正确 |
| Word转PDF失败 | `libreoffice --version` 确认已安装 |

---

## 十、联系信息

如遇问题，请联系项目负责人。
