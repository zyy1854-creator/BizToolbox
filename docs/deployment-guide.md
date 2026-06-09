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

### 2.5 安装 PostgreSQL 中文分词扩展（zhparser）

用于联行号查询的全文搜索功能：

```bash
# 安装编译依赖
sudo apt install -y postgresql-server-dev-all build-essential

# 下载并安装 zhparser
git clone https://github.com/amutu/zhparser.git
cd zhparser
SCRAM_SHA_256=on make && sudo make install

# 在数据库中启用扩展
sudo -u postgres psql -d biztoolbox -c "CREATE EXTENSION zhparser;"

# 创建全文搜索配置
sudo -u postgres psql -d biztoolbox -c "CREATE TEXT SEARCH CONFIGURATION zh (PARSER = zhparser);"
sudo -u postgres psql -d biztoolbox -c "ALTER TEXT SEARCH CONFIGURATION zh ADD MAPPING FOR n,v,a,i,e,l WITH simple;"
```

验证安装：
```bash
sudo -u postgres psql -d biztoolbox -c "SELECT * FROM pg_ts_config WHERE cfgname = 'zh';"
```

预期返回包含 `zh` 配置行。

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

执行 Alembic 迁移以添加全文搜索索引：

```bash
cd /home/ubuntu/biztoolbox/backend
source venv/bin/activate

# 查看待执行的迁移
alembic current

# 执行迁移
alembic upgrade head
```

迁移会自动：
- 创建 `search_vector` 列
- 创建 GIN 索引
- 创建自动更新触发器
- 为现有数据生成全文搜索向量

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
    client_max_body_size 100m;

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

    client_max_body_size 100m;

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

创建数据库备份脚本：

```bash
sudo nano /etc/cron.daily/biztoolbox-backup
```

```bash
#!/bin/bash
BACKUP_DIR=/home/ubuntu/backups
mkdir -p $BACKUP_DIR
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump -U biztoolbox biztoolbox > $BACKUP_DIR/biztoolbox_$DATE.sql
# 保留最近7天的备份
find $BACKUP_DIR -name "*.sql" -mtime +7 -delete
```

```bash
sudo chmod +x /etc/cron.daily/biztoolbox-backup
```

---

## 十一、故障排查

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

---

## 十二、监控建议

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
