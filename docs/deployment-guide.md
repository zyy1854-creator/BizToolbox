# BizToolbox 部署上线操作文档

## 一、服务器环境要求

| 依赖 | 最低版本 | 说明 |
|------|----------|------|
| 操作系统 | Ubuntu 20.04+ / CentOS 7+ | 推荐 Ubuntu 22.04 LTS |
| Python | 3.10+ | 后端运行环境 |
| Node.js | 18+ | 前端构建 |
| PostgreSQL | 14+ | 数据库 |
| Nginx | 1.18+ | 反向代理 + 静态文件 |
| LibreOffice | 7.0+ | Word转PDF依赖 |

---

## 二、安装基础环境

### 2.1 更新系统

```bash
sudo apt update && sudo apt upgrade -y
```

### 2.2 安装 Python 3.10+

```bash
sudo apt install -y python3 python3-pip python3-venv
```

验证：
```bash
python3 --version   # 应显示 3.10+
```

### 2.3 安装 Node.js 18+

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

验证：
```bash
node --version     # 应显示 v18+ 或 v20+
npm --version
```

### 2.4 安装 PostgreSQL

```bash
sudo apt install -y postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

创建数据库和用户：
```bash
sudo -u postgres psql
```

在 psql 中执行：
```sql
CREATE USER biztoolbox WITH PASSWORD '你的密码';
CREATE DATABASE biztoolbox OWNER biztoolbox;
\q
```

### 2.5 安装 PostgreSQL pg_trgm 扩展

用于联行号查询的模糊搜索功能：

```bash
# pg_trgm 通常已包含在 postgresql-contrib 中
sudo apt install -y postgresql-contrib-14

# 启用扩展
sudo -u postgres psql -d biztoolbox -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
```

验证安装：
```bash
sudo -u postgres psql -d biztoolbox -c "SELECT * FROM pg_extension WHERE extname = 'pg_trgm';"
```

预期返回包含 `pg_trgm` 扩展行。

### 2.6 安装 Nginx

```bash
sudo apt install -y nginx
sudo systemctl start nginx
sudo systemctl enable nginx
```

### 2.7 安装 LibreOffice（Word 转 PDF 依赖）

```bash
sudo apt install -y libreoffice-core libreoffice-writer
```

---

## 三、部署项目

### 3.1 上传项目文件

将整个 `BizToolbox` 目录上传到服务器，例如放在：

```bash
/home/ubuntu/biztoolbox/
```

### 3.2 配置环境变量

```bash
cd /home/ubuntu/biztoolbox
cp backend/.env.example backend/.env
nano backend/.env
```

按实际情况填写以下配置：

```env
# 生产环境前端地址（必填）
FRONTEND_URL=https://tools.你的公司域名.com

# 数据库连接（必填）
DATABASE_URL=postgresql+asyncpg://biztoolbox:你的密码@localhost:5432/biztoolbox

# JWT密钥：用以下命令生成
# python3 -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=此处填入生成的64字符随机密钥

# 钉钉应用配置（必填）
DINGTALK_APP_KEY=你的钉钉AppKey
DINGTALK_APP_SECRET=你的钉钉AppSecret
DINGTALK_REDIRECT_URI=https://tools.你的公司域名.com/api/auth/callback

# 文件存储目录
UPLOAD_DIR=./uploads

# 初始管理员钉钉ID（你自己的钉钉openId）
INITIAL_ADMIN_DINGTALK_ID=你的钉钉openId
```

> ⚠️ **SECRET_KEY 生成命令：**
> ```bash
> python3 -c "import secrets; print(secrets.token_hex(32))"
> ```

### 3.3 安装后端依赖

```bash
cd /home/ubuntu/biztoolbox/backend

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3.4 初始化数据库

```bash
# 创建上传目录
mkdir -p uploads/{software,shared-tools/pending,shared-tools/published,temp}

# 启动后端（会自动创建数据库表）
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

看到以下输出说明启动成功：
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

按 `Ctrl+C` 停止。

### 3.5 执行数据库迁移

执行 Alembic 迁移以添加模糊搜索索引：

```bash
cd /home/ubuntu/biztoolbox/backend
source venv/bin/activate

# 查看待执行的迁移
alembic current

# 执行迁移
alembic upgrade head
```

迁移会自动为 `branch_name` 和 `bank_name` 字段创建 GIN 索引，加速模糊搜索。

### 3.6 构建前端

### 3.5 构建前端

```bash
cd /home/ubuntu/biztoolbox/frontend
npm install
npm run build
```

构建产物在 `frontend/dist/` 目录。

---

## 四、配置 Nginx

### 4.1 创建 Nginx 配置

```bash
sudo nano /etc/nginx/sites-available/biztoolbox
```

```nginx
upstream biztoolbox_backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name tools.你的公司域名.com;

    # 上传文件大小限制
    client_max_body_size 1024m;

    # 后端 API
    location /api {
        proxy_pass http://biztoolbox_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;  # PDF转换可能需要较长时间
    }

    # 前端静态文件
    location / {
        root /home/ubuntu/biztoolbox/frontend/dist;
        index index.html;
        try_files $uri $uri/ /index.html;
    }
}
```

### 4.2 启用站点

```bash
sudo ln -s /etc/nginx/sites-available/biztoolbox /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default   # 移除默认站点
sudo nginx -t   # 检查配置语法
sudo systemctl reload nginx
```

---

## 五、配置后端为系统服务

创建 systemd 服务文件，让后端在后台持续运行：

```bash
sudo nano /etc/systemd/system/biztoolbox.service
```

```ini
[Unit]
Description=BizToolbox Backend
After=network.target postgresql.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/biztoolbox/backend
Environment=PATH=/home/ubuntu/biztoolbox/backend/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=/home/ubuntu/biztoolbox/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl start biztoolbox
sudo systemctl enable biztoolbox
sudo systemctl status biztoolbox   # 检查运行状态
```

---

## 六、配置 HTTPS

### 方案一：Let's Encrypt 免费证书（推荐，需域名）

使用 Let's Encrypt 免费 SSL 证书：

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d tools.你的公司域名.com
```

选择 `2: Redirect` 将 HTTP 自动重定向到 HTTPS。

证书会自动续期，可手动测试：
```bash
sudo certbot renew --dry-run
```

### 方案二：自签名证书（无域名/临时测试）

如果没有域名，可以使用自签名证书实现 HTTPS 加密：

**1. 生成自签名证书**

```bash
# 创建证书目录
sudo mkdir -p /etc/nginx/ssl

# 生成私钥和证书（有效期 365 天）
# 将 YOUR_SERVER_IP 替换为你的服务器公网 IP
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/server.key \
  -out /etc/nginx/ssl/server.crt \
  -subj "/CN=YOUR_SERVER_IP"
```

**2. 更新 Nginx 配置**

修改 `/etc/nginx/sites-available/biztoolbox`：

```nginx
# HTTP 重定向到 HTTPS
server {
    listen 80;
    server_name YOUR_SERVER_IP;
    return 301 https://$host$request_uri;
}

# HTTPS 主配置
server {
    listen 443 ssl;
    server_name YOUR_SERVER_IP;

    # 自签名证书
    ssl_certificate /etc/nginx/ssl/server.crt;
    ssl_certificate_key /etc/nginx/ssl/server.key;

    # SSL 优化
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    client_max_body_size 1024m;

    # ... 其余配置保持不变（gzip、location 等）
}
```

或直接使用项目中的配置文件：
```bash
sudo cp /home/ubuntu/biztoolbox/deploy/nginx.conf /etc/nginx/sites-available/biztoolbox
```

**3. 测试并重载 Nginx**

```bash
sudo nginx -t
sudo systemctl reload nginx
```

**4. 开放防火墙端口**

```bash
sudo ufw allow 443
# 或使用 firewalld
sudo firewall-cmd --add-port=443/tcp --permanent
sudo firewall-cmd --reload
```

**5. 更新后端环境变量**

修改 `backend/.env`：

```env
FRONTEND_URL=https://YOUR_SERVER_IP
DINGTALK_REDIRECT_URI=https://YOUR_SERVER_IP/api/auth/callback
```

重启后端：
```bash
sudo systemctl restart biztoolbox
```

**6. 更新钉钉回调地址**

在 [钉钉开放平台](https://open-dev.dingtalk.com/) 修改应用的回调地址为：
```
https://YOUR_SERVER_IP/api/auth/callback
```

**7. 浏览器访问**

访问 `https://YOUR_SERVER_IP`，浏览器会显示证书警告：

| 浏览器 | 操作步骤 |
|-------|---------|
| Chrome | 点击 "高级" → "继续前往 xxx（不安全）" |
| Edge | 点击 "高级" → "继续前往 xxx（不安全）" |
| Firefox | 点击 "高级" → "接受风险并继续" |

> ⚠️ **注意**：自签名证书仅适用于内部测试，数据传输是加密的，但浏览器不信任该证书。长期使用建议申请域名并备案。

---

## 七、验证部署

### 7.1 健康检查

```bash
curl http://localhost:8000/api/health
```

预期返回：
```json
{
  "status": "ok",
  "name": "BizToolbox",
  "checks": {
    "database": "ok",
    "dingtalk": "configured"
  }
}
```

### 7.2 前端页面

浏览器访问 `https://tools.你的公司域名.com`，应看到登录页面。

### 7.3 钉钉登录

1. 确保已在[钉钉开放平台](https://open-dev.dingtalk.com/)创建应用
2. 应用配置：
   - 回调域名设为 `https://tools.你的公司域名.com`
   - 回调URL完整路径：`https://tools.你的公司域名.com/api/auth/callback`
3. 点击"钉钉登录"按钮，扫码或账号登录

### 7.4 常用管理命令

```bash
# 查看后端日志
sudo journalctl -u biztoolbox -f

# 重启后端
sudo systemctl restart biztoolbox

# 查看后端状态
sudo systemctl status biztoolbox

# 重新加载 Nginx
sudo systemctl reload nginx

# 重新构建前端（更新后）
cd /home/ubuntu/biztoolbox/frontend && npm run build

# 重新安装后端依赖（更新后）
cd /home/ubuntu/biztoolbox/backend && source venv/bin/activate && pip install -r requirements.txt
sudo systemctl restart biztoolbox
```

---

## 八、防火墙配置

```bash
sudo ufw allow 22      # SSH
sudo ufw allow 80      # HTTP
sudo ufw allow 443     # HTTPS
sudo ufw enable
sudo ufw status
```

---

## 九、首次登录设置

1. 将你的钉钉 `openId` 填入 `.env` 的 `INITIAL_ADMIN_DINGTALK_ID`
2. 用钉钉扫码登录平台
3. 你的账号将自动设为**管理员**
4. 进入"后台管理 → 用户管理"，可以为其他同事设置管理员
5. 进入"后台管理 → 分类管理"，创建软件和工具的分类
6. 进入"后台管理 → 软件管理"，添加公司授权软件

---

## 十、定时备份

项目自带备份脚本 `scripts/backup.sh`，支持数据库、上传文件和环境配置的自动备份。

### 10.1 配置 cron 定时任务

```bash
crontab -e
```

添加以下内容：

```cron
# 每天凌晨 2 点自动备份
0 2 * * * /home/YOUR_USER/BizToolbox/scripts/backup.sh >> /home/YOUR_USER/logs/backup.log 2>&1
# 每小时清理临时文件
0 * * * * find /home/YOUR_USER/BizToolbox/backend/uploads/temp -type f -mmin +60 -delete 2>/dev/null
```

> **注意：** 将 `YOUR_USER` 替换为实际用户名。

### 10.2 给脚本添加执行权限

```bash
chmod +x /home/YOUR_USER/BizToolbox/scripts/backup.sh
```

### 10.3 手动执行验证

```bash
/home/YOUR_USER/BizToolbox/scripts/backup.sh
```

成功后会显示备份文件列表和总大小。

### 10.4 备份内容说明

| 备份项 | 文件格式 | 说明 |
|--------|----------|------|
| 数据库 | `db_YYYYMMDD_HHMMSS.dump` | PostgreSQL 自定义格式，支持选择性恢复 |
| 上传文件 | `uploads_YYYYMMDD_HHMMSS.tar.gz` | 软件包、共享工具等用户上传文件 |
| 环境配置 | `env_YYYYMMDD_HHMMSS` | .env 文件副本（权限 600） |

### 10.5 恢复数据库

```bash
# 查看备份内容（不恢复）
pg_restore -l /home/YOUR_USER/backups/db_XXXXXXXX_XXXXXX.dump

# 完整恢复（先创建空数据库）
sudo -u postgres psql -c "DROP DATABASE biztoolbox;"
sudo -u postgres psql -c "CREATE DATABASE biztoolbox OWNER biztoolbox;"
PGPASSWORD='你的数据库密码' pg_restore -h localhost -U biztoolbox -d biztoolbox /home/YOUR_USER/backups/db_XXXXXXXX_XXXXXX.dump

# 选择性恢复（只恢复特定表）
PGPASSWORD='你的数据库密码' pg_restore -h localhost -U biztoolbox -d biztoolbox -t users /home/YOUR_USER/backups/db_XXXXXXXX_XXXXXX.dump
```

> **注意：** PostgreSQL 默认 local 连接使用 peer 认证，非 postgres 用户需加 `-h localhost` 走 TCP 密码认证。备份脚本会自动从 `.env` 读取密码，无需手动配置。

### 10.6 恢复上传文件

```bash
tar -xzf /home/YOUR_USER/backups/uploads_XXXXXXXX_XXXXXX.tar.gz -C /home/YOUR_USER/BizToolbox/backend/
```

---

## 十一、日志轮转

系统日志（journalctl）默认无大小限制，长期运行会占满磁盘。建议配置限制。

### 11.1 配置 journald 日志限制

```bash
sudo nano /etc/systemd/journald.conf
```

修改以下配置：

```ini
[Journal]
SystemMaxUse=200M       # 日志最大占用 200MB
SystemMaxFiles=10       # 最多保留 10 个日志文件
MaxRetentionSec=7day    # 日志最多保留 7 天
```

重启 journald 生效：

```bash
sudo systemctl restart systemd-journald
```

### 11.2 验证日志配置

```bash
journalctl --disk-usage
```

### 11.3 手动清理日志（可选）

```bash
# 只保留最近 3 天的日志
sudo journalctl --vacuum-time=3d

# 只保留 100MB 日志
sudo journalctl --vacuum-size=100M
```

---

## 十二、故障排查

| 问题 | 排查步骤 |
|------|----------|
| 后端启动失败 | `sudo journalctl -u biztoolbox -n 50` 查看错误日志 |
| 数据库连接失败 | `sudo -u postgres psql -c "\l"` 检查数据库是否存在 |
| 钉钉登录失败 | 检查 `.env` 中 `DINGTALK_*` 配置，确认回调URL与钉钉后台一致 |
| 文件上传失败 | 检查 `uploads/` 目录权限：`chmod -R 755 uploads/` |
| Word转PDF失败 | `libreoffice --version` 确认已安装 |
| 502 Bad Gateway | 检查后端是否运行：`sudo systemctl status biztoolbox` |
| 前端白屏 | 检查 Nginx root 路径是否指向正确的 dist 目录 |
| SECRET_KEY未配置 | `.env` 中 `SECRET_KEY` 必须设置至少32字符 |
| 上传文件 413 错误 | 检查 Nginx `client_max_body_size` 配置，软件上传需设为 `1024m` |

---

## 十三、监控建议

```bash
# 磁盘使用（上传文件会占用空间）
df -h

# 后端进程
ps aux | grep uvicorn

# PostgreSQL 连接数
sudo -u postgres psql -c "SELECT count(*) FROM pg_stat_activity;"

# 清理临时文件（建议加入 crontab 每天执行）
find /home/ubuntu/biztoolbox/backend/uploads/temp -type f -mmin +60 -delete
```
