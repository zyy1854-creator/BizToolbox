# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BizToolbox 是一个公司内部工具平台，提供在线工具（密码生成器、JSON格式化等）和文件转换服务（PDF转Word、Word转PDF、图片转PDF），支持软件分发和共享工具上传。使用钉钉 OAuth 登录。

## Development Workflow

### Git 提交和部署流程

**每次修改代码后必须：**

1. 提交到 Git 并推送到远程仓库
2. 在服务器上运行一键更新脚本进行测试

```bash
# 本地提交代码
git add .
git commit -m "描述性提交信息"
git push origin main

# 在服务器上更新（SSH 登录后执行）
cd /home/YOUR_USER/BizToolbox
bash deploy/update.sh
```

**重要提示：**
- 本项目**不进行本地测试**，所有测试在服务器上进行
- 提交信息应清晰描述改动内容
- 推送后立即在服务器更新并测试

### 数据库迁移

涉及数据库修改时，需要先在服务器执行迁移：

```bash
# 在服务器上执行
cd /home/YOUR_USER/BizToolbox/backend
source venv/bin/activate
alembic revision --autogenerate -m "描述迁移内容"
alembic upgrade head

# 然后运行更新脚本
bash deploy/update.sh
```

### 服务器管理命令

```bash
# 查看后端日志
sudo journalctl -u biztoolbox -f

# 重启后端服务
sudo systemctl restart biztoolbox

# 查看服务状态
sudo systemctl status biztoolbox

# 重新加载 Nginx
sudo systemctl reload nginx
```

## Architecture

### Backend (Python/FastAPI)

**核心架构：**

- `app/api/` - API 路由端点（auth、tools、software、shared_tools、categories、users）
- `app/models/` - SQLAlchemy 数据模型
- `app/schemas/` - Pydantic 请求/响应模型
- `app/services/` - 业务逻辑层（认证、钉钉集成、文件存储、OCR、任务管理）
- `app/processors/` - 文件处理器（基类 + PDF/Word/图片转换实现）
- `app/utils/` - 工具函数（依赖注入、安全）
- `app/config.py` - Pydantic Settings 配置管理
- `app/database.py` - 异步 SQLAlchemy 配置（优化连接池）
- `app/main.py` - FastAPI 应用入口

**依赖注入认证：**

```python
from app.utils.dependencies import get_current_user, get_admin_user
from app.models.user import User

# 普通用户认证
@router.get("/protected")
async def protected_route(current_user: User = Depends(get_current_user)):
    return {"user_id": current_user.id}

# 管理员认证
@router.get("/admin-only")
async def admin_route(admin_user: User = Depends(get_admin_user)):
    return {"message": "管理员专属"}
```

### Frontend (Vue 3)

**核心架构：**

- `src/api/` - API 客户端（axios 封装）
- `src/stores/` - Pinia 状态管理（auth）
- `src/router/` - Vue Router 路由配置（路由守卫控制权限）
- `src/views/` - 页面组件
  - `views/tools/` - 在线工具页面（纯前端）
  - `views/admin/` - 管理后台页面
- `src/components/` - 公共组件

**路由守卫：**

路由通过 `meta.requiresAuth` 和 `meta.requiresAdmin` 控制访问权限。新增管理页面时需同时设置两个标记。

## Key Patterns

### 文件处理器扩展

新增文件转换工具时，继承 `FileProcessor` 基类：

```python
# backend/app/processors/new_processor.py
from app.processors.base import FileProcessor

class NewProcessor(FileProcessor):
    async def process(self, input_path: str, output_path: str) -> str:
        # 实现转换逻辑
        pass
```

然后在 `api/tools.py` 的 `PROCESSORS` 字典中注册。

### 配置管理

所有配置通过 `app/config.py` 的 `Settings` 类管理，从 `.env` 文件加载。新增配置项时在 `Settings` 类中添加字段。

### OCR 智能选择系统

PDF 转 Word 时自动选择最优 OCR 方式：

```
选择策略：
- 图片页 ≤ 5 且内存 ≤ 200MB → 本地 RapidOCR
- 图片页 > 5 或内存 > 200MB → 云端 OCR（百度/腾讯）
- 云端失败 → 自动降级本地
```

相关文件：
- `services/pdf_analyzer.py` - 分析 PDF 结构
- `services/cloud_ocr.py` - 百度/腾讯 OCR API 封装
- `services/ocr_selector.py` - 智能选择策略
- `processors/pdf_to_word.py` - 支持 local/baidu/tencent 三种模式

云端 OCR 配置（.env）：
```
BAIDU_OCR_API_KEY=xxx
BAIDU_OCR_SECRET_KEY=xxx
TENCENT_OCR_SECRET_ID=xxx
TENCENT_OCR_SECRET_KEY=xxx
```

### 下载服务

所有文件下载使用临时 Token 机制，让浏览器原生下载管理器显示进度：

```
流程：
1. 前端请求 /download-token 端点
2. 后端生成 5 分钟有效的临时 Token
3. 前端用 window.location.href 访问 /download/{token}
4. 浏览器接管下载，显示进度
```

相关文件：
- `services/download_service.py` - Token 生成与验证
- `api/tools.py` - `/download/{token}` 通用端点

### 定时任务

后端包含定时清理任务（每小时执行）：
- 清理过期的下载 token
- 清理旧的异步任务
- 自动停用长期未登录的非管理员用户（默认 30 天）

## Dependencies

### Backend
- FastAPI + Uvicorn（Web 框架）
- SQLAlchemy 2.0（异步 ORM）
- asyncpg（PostgreSQL 异步驱动）
- python-jose（JWT）
- python-docx, PyPDF2, pdf2docx, Pillow, reportlab（文件处理）
- rapidocr-onnxruntime（本地 OCR）
- httpx（异步 HTTP 客户端，用于云端 OCR API）

### Frontend
- Vue 3 + Vite
- Element Plus（UI 组件库，中文语言包）
- Pinia（状态管理）
- Vue Router
- Axios

## Server Deployment

服务器部署路径：`/home/YOUR_USER/BizToolbox`

完整部署流程见 `docs/deployment-guide.md`，要点：
- 后端使用 systemd 托管，多 worker 运行
- 前端构建后由 Nginx 托管静态文件
- Nginx 反向代理 `/api` 到后端
- Word 转 PDF 依赖服务器安装 LibreOffice

### 低配服务器优化（2核2GB）

数据库连接池配置（`database.py`）：
```python
pool_size=5,       # 降低连接数
max_overflow=2,
pool_pre_ping=True
```

### 服务器依赖

```bash
# 中文字体（Word 转 PDF）
sudo apt install fonts-wqy-zenhei fonts-wqy-microhei fonts-noto-cjk -y
```
