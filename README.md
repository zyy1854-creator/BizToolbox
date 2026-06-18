# BizToolbox

企业内部工具平台，集成在线工具、文件转换服务、软件分发和共享工具上传功能。

> **注意：** 本项目使用钉钉 OAuth 登录，需在钉钉开放平台创建应用并配置相关信息。

## ✨ 功能特性

### 📱 在线工具
- **密码生成器** - 自定义长度和字符类型
- **JSON 格式化** - JSON 美化、压缩、校验
- **Base64 编解码** - 文本与 Base64 互转
- **URL 编解码** - URL 编码与解码
- **时间戳转换** - 时间戳与日期时间互转
- **正则测试** - 正则表达式在线测试

### 📄 文件转换
- **PDF 转 Word** - 支持扫描件 OCR 识别
- **Word 转 PDF** - 保持格式一致性
- **图片转 PDF** - 多图合并为一个 PDF
- **PDF 拆分/合并/压缩** - PDF 文件处理
- **Excel 合并/拆分/转换** - Excel 文件处理

### 💾 软件分发
- 企业授权软件下载
- 专业软件官网链接
- 开源软件资源

### 🛠️ 工具分享
- 员工上传自制工具
- 管理员审核机制
- 工具分类管理

## 🛠️ 技术栈

| 层面 | 技术 |
|------|------|
| 前端 | Vue 3 + Element Plus + Vite |
| 后端 | Python FastAPI + SQLAlchemy 2.0 |
| 数据库 | PostgreSQL |
| 认证 | 钉钉 OAuth 2.0 |
| 部署 | Nginx + Uvicorn + systemd |

## 📁 项目结构

```
BizToolbox/
├── backend/                # 后端服务
│   ├── app/
│   │   ├── api/           # API 路由
│   │   ├── models/        # 数据模型
│   │   ├── schemas/       # Pydantic 模型
│   │   ├── services/      # 业务逻辑
│   │   ├── processors/    # 文件处理器
│   │   └── utils/         # 工具函数
│   ├── alembic/           # 数据库迁移
│   └── requirements.txt   # Python 依赖
├── frontend/              # 前端应用
│   ├── src/
│   │   ├── api/          # API 客户端
│   │   ├── stores/       # Pinia 状态管理
│   │   ├── router/       # 路由配置
│   │   ├── views/        # 页面组件
│   │   └── components/   # 公共组件
│   └── package.json      # Node 依赖
├── deploy/               # 部署脚本
└── docs/                 # 文档
```

## 🚀 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- PostgreSQL 14+

### 后端启动

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填写数据库连接、钉钉应用信息等

# 初始化数据库
alembic upgrade head

# 启动开发服务器
uvicorn app.main:app --reload
```

### 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

### 环境变量配置

创建 `backend/.env` 文件：

```env
# 数据库
DATABASE_URL=postgresql+asyncpg://user:password@localhost/biztoolbox

# 钉钉 OAuth（需在钉钉开放平台创建应用）
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_REDIRECT_URI=http://localhost:5173/api/auth/callback

# JWT 密钥（建议使用 32 位以上随机字符串）
SECRET_KEY=your_secret_key

# 文件存储
UPLOAD_DIR=./uploads

# 初始管理员（钉钉用户 ID）
INITIAL_ADMIN_DINGTALK_ID=xxx
```

## 📖 开发指南

### 添加在线工具

**前端工具**（纯浏览器运行）：
1. 在 `frontend/src/views/tools/` 创建 Vue 组件
2. 在工具列表中注册

**后端工具**（需要服务器处理）：
1. 在 `backend/app/processors/` 创建处理器类，继承 `FileProcessor`
2. 在 `api/tools.py` 的 `PROCESSORS` 字典中注册

### 数据库迁移

```bash
# 创建迁移
alembic revision --autogenerate -m "描述迁移内容"

# 执行迁移
alembic upgrade head
```

### API 文档

启动后端后访问：
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 📦 部署说明

详细部署流程见 [docs/deployment-guide.md](docs/deployment-guide.md)

### Docker 部署（推荐）

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d
```

### 手动部署

```bash
# 服务器上执行
cd /path/to/BizToolbox
bash deploy/update.sh
```

### 服务管理

```bash
# 查看后端日志
sudo journalctl -u biztoolbox -f

# 重启后端服务
sudo systemctl restart biztoolbox

# 重新加载 Nginx
sudo systemctl reload nginx
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代高性能 Python Web 框架
- [Vue.js](https://vuejs.org/) - 渐进式 JavaScript 框架
- [Element Plus](https://element-plus.org/) - Vue 3 UI 组件库
- [pdf2docx](https://github.com/dothinking/pdf2docx) - PDF 转 Word 库