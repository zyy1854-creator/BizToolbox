# 公司内部工具平台 实现计划

> **对于智能工作者：** 必需子技能：使用 superpowers:subagent-driven-development（推荐）或 superpowers:executing-plans 来逐个任务实现此计划。步骤使用 checkbox（`- [ ]`）语法进行跟踪。

**目标：** 构建公司内部工具平台，支持在线工具、软件下载、工具分享三大功能模块

**架构：** Vue 3 前端通过 HTTP API 与 FastAPI 后端通信，PostgreSQL 存储数据，本地文件系统存储上传文件

**技术栈：** Vue 3 + Element Plus, Python FastAPI + SQLAlchemy, PostgreSQL, DingTalk OAuth, JWT

---

## 文件结构概览

```
BizToolbox/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI 应用入口
│   │   ├── config.py            # 配置管理
│   │   ├── database.py          # 数据库连接与会话
│   │   ├── models/              # SQLAlchemy 模型
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── software.py
│   │   │   ├── shared_tool.py
│   │   │   ├── online_tool.py
│   │   │   ├── category.py
│   │   │   └── download_log.py
│   │   ├── schemas/             # Pydantic 模式
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── software.py
│   │   │   ├── shared_tool.py
│   │   │   ├── online_tool.py
│   │   │   └── category.py
│   │   ├── api/                 # API 路由
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── tools.py
│   │   │   ├── software.py
│   │   │   ├── shared_tools.py
│   │   │   ├── categories.py
│   │   │   └── users.py
│   │   ├── services/            # 业务逻辑
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── dingtalk.py
│   │   │   └── storage.py
│   │   ├── processors/          # 文件处理器（PDF互转等）
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── pdf_to_word.py
│   │   │   ├── word_to_pdf.py
│   │   │   └── image_to_pdf.py
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── security.py      # JWT、密码工具
│   │       └── dependencies.py  # FastAPI 依赖项
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_software.py
│   │   └── test_shared_tools.py
│   ├── requirements.txt
│   ├── alembic.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── main.js
│   │   ├── App.vue
│   │   ├── router/
│   │   │   └── index.js
│   │   ├── stores/
│   │   │   ├── auth.js
│   │   │   └── user.js
│   │   ├── views/
│   │   │   ├── Home.vue
│   │   │   ├── Login.vue
│   │   │   ├── Tools.vue
│   │   │   ├── tools/
│   │   │   │   ├── PasswordGenerator.vue
│   │   │   │   ├── JsonFormatter.vue
│   │   │   │   ├── Base64Tool.vue
│   │   │   │   ├── UrlCodec.vue
│   │   │   │   ├── TimestampConverter.vue
│   │   │   │   ├── RegexTester.vue
│   │   │   │   ├── PdfToWord.vue
│   │   │   │   ├── WordToPdf.vue
│   │   │   │   └── ImageToPdf.vue
│   │   │   ├── Software.vue
│   │   │   ├── SharedTools.vue
│   │   │   ├── UploadTool.vue
│   │   │   └── admin/
│   │   │       ├── SoftwareManage.vue
│   │   │       ├── ReviewTools.vue
│   │   │       ├── CategoryManage.vue
│   │   │       └── UserManage.vue
│   │   ├── components/
│   │   │   ├── AppLayout.vue
│   │   │   └── AuthGuard.vue
│   │   ├── api/
│   │   │   └── index.js
│   │   └── utils/
│   │       └── auth.js
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
│   └── superpowers/
│       ├── specs/
│       │   └── 2026-05-14-internal-tool-platform-design.md
│       └── plans/
│           └── 2026-05-14-internal-tool-platform-plan.md
└── .gitignore
```

---

## 阶段一：项目基础设施

### 任务 1: 初始化项目结构与配置

**文件：**
- 创建：`backend/requirements.txt`
- 创建：`backend/app/__init__.py`
- 创建：`backend/app/config.py`
- 创建：`backend/app/main.py`
- 创建：`backend/.env.example`
- 创建：`.gitignore`

- [ ] **步骤 1: 创建 .gitignore**

```gitignore
__pycache__/
*.pyc
.env
.venv/
venv/
node_modules/
dist/
uploads/
*.egg-info/
.DS_Store
```

- [ ] **步骤 2: 创建 requirements.txt**

```txt
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy==2.0.35
asyncpg==0.29.0
psycopg2-binary==2.9.9
alembic==1.13.2
pydantic==2.9.0
pydantic-settings==2.5.0
python-jose[cryptography]==3.3.0
python-multipart==0.0.9
aiofiles==24.1.0
httpx==0.27.0
python-docx==1.1.2
PyPDF2==3.0.1
pdf2docx==0.5.8
Pillow==10.4.0
reportlab==4.2.0
pytest==8.3.0
pytest-asyncio==0.23.0
httpx==0.27.0
```

- [ ] **步骤 3: 创建 app/__init__.py**

```python
```

- [ ] **步骤 4: 创建 app/config.py**

```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "BizToolbox"
    debug: bool = False
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/biztoolbox"
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    dingtalk_app_key: str = ""
    dingtalk_app_secret: str = ""
    dingtalk_redirect_uri: str = ""
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 100
    allowed_extensions: list[str] = [".exe", ".zip", ".rar", ".7z", ".py", ".sh", ".bat", ".ps1", ".msi", ".dmg", ".pkg", ".deb", ".rpm"]
    initial_admin_dingtalk_id: str = ""

    model_config = {"env_file": ".env"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

- [ ] **步骤 5: 创建 .env.example**

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/biztoolbox
SECRET_KEY=change-me-in-production
DINGTALK_APP_KEY=your_app_key
DINGTALK_APP_SECRET=your_app_secret
DINGTALK_REDIRECT_URI=http://localhost:5173/auth/callback
UPLOAD_DIR=./uploads
INITIAL_ADMIN_DINGTALK_ID=admin_dingtalk_id
```

- [ ] **步骤 6: 创建 app/main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "name": settings.app_name}
```

- [ ] **步骤 7: 提交**

```bash
git add .
git commit -m "feat: initialize project structure and configuration"
```

---

### 任务 2: 数据库连接与基础模型

**文件：**
- 创建：`backend/app/database.py`
- 创建：`backend/app/models/__init__.py`
- 创建：`backend/app/models/user.py`
- 创建：`backend/app/models/category.py`
- 创建：`backend/app/models/online_tool.py`
- 创建：`backend/app/models/software.py`
- 创建：`backend/app/models/shared_tool.py`
- 创建：`backend/app/models/download_log.py`

- [ ] **步骤 1: 创建 app/database.py**

```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=settings.debug)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

- [ ] **步骤 2: 创建 app/models/__init__.py**

```python
from app.models.user import User
from app.models.category import Category
from app.models.online_tool import OnlineTool
from app.models.software import Software
from app.models.shared_tool import SharedTool
from app.models.download_log import DownloadLog
```

- [ ] **步骤 3: 创建 app/models/user.py**

```python
from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dingtalk_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

- [ ] **步骤 4: 创建 app/models/category.py**

```python
from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(20))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
```

- [ ] **步骤 5: 创建 app/models/online_tool.py**

```python
from sqlalchemy import String, Integer, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class OnlineTool(Base):
    __tablename__ = "online_tools"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(20))
    component_path: Mapped[str | None] = mapped_column(String(100), nullable=True)
    processor: Mapped[str | None] = mapped_column(String(100), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
```

- [ ] **步骤 6: 创建 app/models/software.py**

```python
from sqlalchemy import String, Integer, BigInteger, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class Software(Base):
    __tablename__ = "software"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50))
    os_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    link_type: Mapped[str] = mapped_column(String(20))
    download_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
```

- [ ] **步骤 7: 创建 app/models/shared_tool.py**

```python
from sqlalchemy import String, Integer, BigInteger, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class SharedTool(Base):
    __tablename__ = "shared_tools"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(50))
    os_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    file_path: Mapped[str] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    reject_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

- [ ] **步骤 8: 创建 app/models/download_log.py**

```python
from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class DownloadLog(Base):
    __tablename__ = "download_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    resource_type: Mapped[str] = mapped_column(String(20))
    resource_id: Mapped[int] = mapped_column(Integer)
    downloaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

- [ ] **步骤 9: 提交**

```bash
git add backend/app/models/ backend/app/database.py
git commit -m "feat: add database models"
```

---

### 任务 3: Pydantic 模式定义

**文件：**
- 创建：`backend/app/schemas/__init__.py`
- 创建：`backend/app/schemas/user.py`
- 创建：`backend/app/schemas/software.py`
- 创建：`backend/app/schemas/shared_tool.py`
- 创建：`backend/app/schemas/online_tool.py`
- 创建：`backend/app/schemas/category.py`

- [ ] **步骤 1: 创建 app/schemas/user.py**

```python
from pydantic import BaseModel
from datetime import datetime


class UserOut(BaseModel):
    id: int
    dingtalk_id: str
    username: str
    email: str | None
    avatar: str | None
    is_admin: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserAdminUpdate(BaseModel):
    is_admin: bool
```

- [ ] **步骤 2: 创建 app/schemas/software.py**

```python
from pydantic import BaseModel
from datetime import datetime


class SoftwareCreate(BaseModel):
    name: str
    version: str | None = None
    description: str | None = None
    category: str
    os_type: str | None = None
    link_type: str
    download_url: str | None = None


class SoftwareUpdate(BaseModel):
    name: str | None = None
    version: str | None = None
    description: str | None = None
    category: str | None = None
    os_type: str | None = None
    link_type: str | None = None
    download_url: str | None = None


class SoftwareOut(BaseModel):
    id: int
    name: str
    version: str | None
    description: str | None
    category: str
    os_type: str | None
    link_type: str
    download_url: str | None
    file_path: str | None
    file_size: int | None
    download_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **步骤 3: 创建 app/schemas/shared_tool.py**

```python
from pydantic import BaseModel
from datetime import datetime


class SharedToolCreate(BaseModel):
    name: str
    description: str | None = None
    category: str
    os_type: str | None = None


class SharedToolOut(BaseModel):
    id: int
    name: str
    description: str | None
    category: str
    os_type: str | None
    file_path: str
    file_size: int
    status: str
    reject_reason: str | None
    uploaded_by: int
    created_at: datetime
    reviewed_by: int | None
    reviewed_at: datetime | None

    model_config = {"from_attributes": True}


class SharedToolApprove(BaseModel):
    pass


class SharedToolReject(BaseModel):
    reason: str
```

- [ ] **步骤 4: 创建 app/schemas/online_tool.py**

```python
from pydantic import BaseModel


class OnlineToolOut(BaseModel):
    id: int
    name: str
    description: str | None
    category: str
    type: str
    component_path: str | None
    processor: str | None
    icon: str | None
    sort_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class ToolListOut(BaseModel):
    category: str
    tools: list[OnlineToolOut]
```

- [ ] **步骤 5: 创建 app/schemas/category.py**

```python
from pydantic import BaseModel


class CategoryCreate(BaseModel):
    name: str
    type: str
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    name: str | None = None
    type: str | None = None
    sort_order: int | None = None


class CategoryOut(BaseModel):
    id: int
    name: str
    type: str
    sort_order: int

    model_config = {"from_attributes": True}
```

- [ ] **步骤 6: 提交**

```bash
git add backend/app/schemas/
git commit -m "feat: add Pydantic schemas"
```

---

## 阶段二：后端认证与核心业务

### 任务 4: JWT 与安全工具

**文件：**
- 创建：`backend/app/utils/__init__.py`
- 创建：`backend/app/utils/security.py`

- [ ] **步骤 1: 创建 app/utils/security.py**

```python
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from app.config import get_settings

settings = get_settings()


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError:
        return None
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/utils/
git commit -m "feat: add JWT security utilities"
```

---

### 任务 5: 钉钉 OAuth 服务

**文件：**
- 创建：`backend/app/services/__init__.py`
- 创建：`backend/app/services/dingtalk.py`

- [ ] **步骤 1: 创建 app/services/dingtalk.py**

```python
import httpx
from urllib.parse import urlencode
from app.config import get_settings

settings = get_settings()

DINGTALK_AUTH_URL = "https://login.dingtalk.com/oauth2/auth"
DINGTALK_TOKEN_URL = "https://api.dingtalk.com/v1.0/oauth2/userAccessToken"
DINGTALK_USERINFO_URL = "https://api.dingtalk.com/v1.0/contact/users/me"


def get_auth_url() -> str:
    params = {
        "redirect_uri": settings.dingtalk_redirect_uri,
        "response_type": "code",
        "client_id": settings.dingtalk_app_key,
        "scope": "openid corpid",
        "prompt": "consent",
    }
    return f"{DINGTALK_AUTH_URL}?{urlencode(params)}"


async def get_access_token(code: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            DINGTALK_TOKEN_URL,
            json={
                "clientId": settings.dingtalk_app_key,
                "clientSecret": settings.dingtalk_app_secret,
                "code": code,
                "grantType": "authorization_code",
            },
        )
        resp.raise_for_status()
        return resp.json()


async def get_user_info(access_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            DINGTALK_USERINFO_URL,
            headers={"x-acs-dingtalk-access-token": access_token},
        )
        resp.raise_for_status()
        return resp.json()
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/services/
git commit -m "feat: add DingTalk OAuth service"
```

---

### 任务 6: 认证 API（钉钉登录回调）

**文件：**
- 创建：`backend/app/services/auth.py`
- 创建：`backend/app/utils/dependencies.py`
- 创建：`backend/app/api/__init__.py`
- 创建：`backend/app/api/auth.py`

- [ ] **步骤 1: 创建 app/services/auth.py**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.config import get_settings
from app.services.dingtalk import get_access_token, get_user_info

settings = get_settings()


async def authenticate_dingtalk_user(db: AsyncSession, code: str) -> tuple[User, str]:
    from app.utils.security import create_access_token

    token_data = await get_access_token(code)
    access_token = token_data["accessToken"]
    user_info = await get_user_info(access_token)

    dingtalk_id = user_info["openId"]
    username = user_info.get("nick", dingtalk_id)
    email = user_info.get("email", None)
    avatar = user_info.get("avatarUrl", None)

    result = await db.execute(select(User).where(User.dingtalk_id == dingtalk_id))
    user = result.scalar_one_or_none()

    if user is None:
        is_admin = (dingtalk_id == settings.initial_admin_dingtalk_id)
        user = User(
            dingtalk_id=dingtalk_id,
            username=username,
            email=email,
            avatar=avatar,
            is_admin=is_admin,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        user.username = username
        if email:
            user.email = email
        if avatar:
            user.avatar = avatar
        await db.commit()
        await db.refresh(user)

    jwt_token = create_access_token({"sub": str(user.id), "is_admin": user.is_admin})
    return user, jwt_token
```

- [ ] **步骤 2: 创建 app/utils/dependencies.py**

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.utils.security import decode_access_token

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证令牌")
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的认证令牌")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    return user


async def get_admin_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    return current_user
```

- [ ] **步骤 3: 创建 app/api/auth.py**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut
from app.services.auth import authenticate_dingtalk_user
from app.services.dingtalk import get_auth_url
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/dingtalk")
async def dingtalk_login():
    return {"auth_url": get_auth_url()}


@router.get("/callback")
async def dingtalk_callback(code: str, db: AsyncSession = Depends(get_db)):
    try:
        user, token = await authenticate_dingtalk_user(db, code)
        return {
            "token": token,
            "user": UserOut.model_validate(user).model_dump(),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"钉钉登录失败: {str(e)}")


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    return {"message": "已登出"}
```

- [ ] **步骤 4: 更新 app/main.py — 注册路由和启动事件**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db
from app.api import auth

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "name": settings.app_name}
```

- [ ] **步骤 5: 提交**

```bash
git add backend/app/services/auth.py backend/app/utils/dependencies.py backend/app/api/ backend/app/main.py
git commit -m "feat: add authentication API with DingTalk OAuth"
```

---

### 任务 7: 软件下载 API

**文件：**
- 创建：`backend/app/api/software.py`

- [ ] **步骤 1: 创建 app/api/software.py**

```python
import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.software import Software
from app.models.download_log import DownloadLog
from app.schemas.software import SoftwareCreate, SoftwareUpdate, SoftwareOut
from app.utils.dependencies import get_current_user, get_admin_user
from app.services.storage import save_upload, delete_file

router = APIRouter(prefix="/api/software", tags=["software"])


@router.get("", response_model=list[SoftwareOut])
async def list_software(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Software)
    if category:
        stmt = stmt.where(Software.category == category)
    stmt = stmt.order_by(Software.updated_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/{software_id}", response_model=SoftwareOut)
async def get_software(
    software_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(select(Software).where(Software.id == software_id))
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")
    return software


@router.get("/{software_id}/download")
async def download_software(
    software_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Software).where(Software.id == software_id))
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")

    software.download_count += 1
    db.add(DownloadLog(user_id=current_user.id, resource_type="software", resource_id=software.id))
    await db.commit()

    if software.file_path and os.path.exists(software.file_path):
        filename = os.path.basename(software.file_path)
        return FileResponse(software.file_path, filename=filename)

    if software.download_url:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=software.download_url)

    raise HTTPException(status_code=404, detail="没有可下载的资源")


@router.post("", response_model=SoftwareOut)
async def create_software(
    name: str = Form(...),
    version: str | None = Form(None),
    description: str | None = Form(None),
    category: str = Form(...),
    os_type: str | None = Form(None),
    link_type: str = Form(...),
    download_url: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    file_path = None
    file_size = None
    if file and file.filename:
        file_path = await save_upload(file, "software")
        file_size = os.path.getsize(file_path)

    software = Software(
        name=name,
        version=version,
        description=description,
        category=category,
        os_type=os_type,
        link_type=link_type,
        download_url=download_url,
        file_path=file_path,
        file_size=file_size,
        created_by=current_user.id,
    )
    db.add(software)
    await db.commit()
    await db.refresh(software)
    return software


@router.put("/{software_id}", response_model=SoftwareOut)
async def update_software(
    software_id: int,
    name: str | None = Form(None),
    version: str | None = Form(None),
    description: str | None = Form(None),
    category: str | None = Form(None),
    os_type: str | None = Form(None),
    link_type: str | None = Form(None),
    download_url: str | None = Form(None),
    file: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(Software).where(Software.id == software_id))
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")

    if file and file.filename:
        if software.file_path:
            await delete_file(software.file_path)
        software.file_path = await save_upload(file, "software")
        software.file_size = os.path.getsize(software.file_path)

    if name is not None:
        software.name = name
    if version is not None:
        software.version = version
    if description is not None:
        software.description = description
    if category is not None:
        software.category = category
    if os_type is not None:
        software.os_type = os_type
    if link_type is not None:
        software.link_type = link_type
    if download_url is not None:
        software.download_url = download_url

    await db.commit()
    await db.refresh(software)
    return software


@router.delete("/{software_id}")
async def delete_software(
    software_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(Software).where(Software.id == software_id))
    software = result.scalar_one_or_none()
    if software is None:
        raise HTTPException(status_code=404, detail="软件不存在")
    if software.file_path:
        await delete_file(software.file_path)
    await db.delete(software)
    await db.commit()
    return {"message": "已删除"}
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/api/software.py
git commit -m "feat: add software CRUD API with file upload"
```

---

### 任务 8: 文件存储服务

**文件：**
- 创建：`backend/app/services/storage.py`

- [ ] **步骤 1: 创建 app/services/storage.py**

```python
import os
import uuid
import aiofiles
from datetime import datetime
from fastapi import UploadFile, HTTPException
from app.config import get_settings

settings = get_settings()


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def _safe_filename(original: str) -> str:
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8]
    safe_name = original.replace("\\", "/").split("/")[-1]
    return f"{ts}_{uid}_{safe_name}"


async def save_upload(file: UploadFile, subdir: str) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.allowed_extensions:
        raise HTTPException(status_code=400, detail=f"不允许的文件类型: {ext}")

    target_dir = os.path.join(settings.upload_dir, subdir)
    _ensure_dir(target_dir)

    filename = _safe_filename(file.filename or "unknown")
    filepath = os.path.join(target_dir, filename)

    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({settings.max_upload_size_mb}MB)")

    async with aiofiles.open(filepath, "wb") as f:
        await f.write(contents)

    return filepath


async def delete_file(filepath: str):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except OSError:
        pass


def ensure_upload_dirs():
    dirs = [
        os.path.join(settings.upload_dir, "software"),
        os.path.join(settings.upload_dir, "shared-tools", "pending"),
        os.path.join(settings.upload_dir, "shared-tools", "published"),
        os.path.join(settings.upload_dir, "temp"),
    ]
    for d in dirs:
        _ensure_dir(d)
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/services/storage.py
git commit -m "feat: add file storage service with size and type validation"
```

---

### 任务 9: 工具分享 API

**文件：**
- 创建：`backend/app/api/shared_tools.py`

- [ ] **步骤 1: 创建 app/api/shared_tools.py**

```python
import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from app.database import get_db
from app.models.user import User
from app.models.shared_tool import SharedTool
from app.models.download_log import DownloadLog
from app.schemas.shared_tool import SharedToolOut, SharedToolReject
from app.utils.dependencies import get_current_user, get_admin_user
from app.services.storage import save_upload, delete_file
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/shared-tools", tags=["shared-tools"])


@router.get("", response_model=list[SharedToolOut])
async def list_shared_tools(
    category: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(SharedTool).where(SharedTool.status == "approved")
    if category:
        stmt = stmt.where(SharedTool.category == category)
    stmt = stmt.order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/my", response_model=list[SharedToolOut])
async def my_shared_tools(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(SharedTool).where(SharedTool.uploaded_by == current_user.id).order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=SharedToolOut)
async def upload_shared_tool(
    name: str = Form(...),
    description: str | None = Form(None),
    category: str = Form(...),
    os_type: str | None = Form(None),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    file_path = await save_upload(file, "shared-tools/pending")
    file_size = os.path.getsize(file_path)

    tool = SharedTool(
        name=name,
        description=description,
        category=category,
        os_type=os_type,
        file_path=file_path,
        file_size=file_size,
        status="pending",
        uploaded_by=current_user.id,
    )
    db.add(tool)
    await db.commit()
    await db.refresh(tool)
    return tool


@router.get("/{tool_id}/download")
async def download_shared_tool(
    tool_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(SharedTool).where(SharedTool.id == tool_id, SharedTool.status == "approved")
    result = await db.execute(stmt)
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在或未审核通过")

    db.add(DownloadLog(user_id=current_user.id, resource_type="shared_tool", resource_id=tool.id))
    await db.commit()

    if os.path.exists(tool.file_path):
        filename = os.path.basename(tool.file_path)
        return FileResponse(tool.file_path, filename=filename)

    raise HTTPException(status_code=404, detail="文件不存在")


@router.get("/pending", response_model=list[SharedToolOut])
async def list_pending(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    stmt = select(SharedTool).where(SharedTool.status == "pending").order_by(SharedTool.created_at.desc())
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/{tool_id}/approve", response_model=SharedToolOut)
async def approve_tool(
    tool_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(SharedTool).where(SharedTool.id == tool_id))
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在")
    if tool.status != "pending":
        raise HTTPException(status_code=400, detail="只能审核待审核状态的工具")

    published_dir = os.path.join(settings.upload_dir, "shared-tools", "published")
    os.makedirs(published_dir, exist_ok=True)
    new_path = os.path.join(published_dir, os.path.basename(tool.file_path))
    shutil.move(tool.file_path, new_path)
    tool.file_path = new_path

    tool.status = "approved"
    tool.reviewed_by = current_user.id
    tool.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(tool)
    return tool


@router.post("/{tool_id}/reject", response_model=SharedToolOut)
async def reject_tool(
    tool_id: int,
    body: SharedToolReject,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(SharedTool).where(SharedTool.id == tool_id))
    tool = result.scalar_one_or_none()
    if tool is None:
        raise HTTPException(status_code=404, detail="工具不存在")
    if tool.status != "pending":
        raise HTTPException(status_code=400, detail="只能审核待审核状态的工具")

    tool.status = "rejected"
    tool.reject_reason = body.reason
    tool.reviewed_by = current_user.id
    tool.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(tool)
    return tool
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/api/shared_tools.py
git commit -m "feat: add shared tools API with review workflow"
```

---

### 任务 10: 分类管理 API

**文件：**
- 创建：`backend/app/api/categories.py`

- [ ] **步骤 1: 创建 app/api/categories.py**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryOut
from app.utils.dependencies import get_current_user, get_admin_user

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
async def list_categories(
    type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Category)
    if type:
        stmt = stmt.where(Category.type == type)
    stmt = stmt.order_by(Category.sort_order)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=CategoryOut)
async def create_category(
    body: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    category = Category(name=body.name, type=body.type, sort_order=body.sort_order)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category


@router.put("/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    body: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if category is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    if body.name is not None:
        category.name = body.name
    if body.type is not None:
        category.type = body.type
    if body.sort_order is not None:
        category.sort_order = body.sort_order
    await db.commit()
    await db.refresh(category)
    return category


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    result = await db.execute(select(Category).where(Category.id == category_id))
    category = result.scalar_one_or_none()
    if category is None:
        raise HTTPException(status_code=404, detail="分类不存在")
    await db.delete(category)
    await db.commit()
    return {"message": "已删除"}
```

- [ ] **步骤 2: 提交**

```bash
git add backend/app/api/categories.py
git commit -m "feat: add categories CRUD API"
```

---

### 任务 11: 用户管理 API

**文件：**
- 创建：`backend/app/api/users.py`

- [ ] **步骤 1: 创建 app/api/users.py**

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserOut, UserAdminUpdate
from app.utils.dependencies import get_admin_user

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()


@router.put("/{user_id}/admin", response_model=UserOut)
async def toggle_admin(
    user_id: int,
    body: UserAdminUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能修改自己的管理员状态")
    user.is_admin = body.is_admin
    await db.commit()
    await db.refresh(user)
    return user
```

- [ ] **步骤 2: 更新 app/main.py — 注册所有路由**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.database import init_db
from app.services.storage import ensure_upload_dirs
from app.api import auth, tools, software, shared_tools, categories, users

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(tools.router)
app.include_router(software.router)
app.include_router(shared_tools.router)
app.include_router(categories.router)
app.include_router(users.router)


@app.on_event("startup")
async def startup():
    await init_db()
    ensure_upload_dirs()


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "name": settings.app_name}
```

- [ ] **步骤 3: 提交**

```bash
git add backend/app/api/users.py backend/app/main.py
git commit -m "feat: add user management API and register all routes"
```

---

### 任务 12: 在线工具 API + 文件处理器

**文件：**
- 创建：`backend/app/processors/__init__.py`
- 创建：`backend/app/processors/base.py`
- 创建：`backend/app/processors/pdf_to_word.py`
- 创建：`backend/app/processors/word_to_pdf.py`
- 创建：`backend/app/processors/image_to_pdf.py`
- 创建：`backend/app/api/tools.py`

- [ ] **步骤 1: 创建 app/processors/base.py**

```python
from abc import ABC, abstractmethod


class FileProcessor(ABC):
    @abstractmethod
    async def process(self, input_path: str, output_path: str) -> str:
        ...
```

- [ ] **步骤 2: 创建 app/processors/pdf_to_word.py**

```python
from pdf2docx import Converter
from app.processors.base import FileProcessor


class PdfToWordProcessor(FileProcessor):
    async def process(self, input_path: str, output_path: str) -> str:
        cv = Converter(input_path)
        cv.convert(output_path)
        cv.close()
        return output_path
```

- [ ] **步骤 3: 创建 app/processors/word_to_pdf.py**

```python
import subprocess
import os
from app.processors.base import FileProcessor


class WordToPdfProcessor(FileProcessor):
    async def process(self, input_path: str, output_path: str) -> str:
        subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir",
             os.path.dirname(output_path), input_path],
            check=True,
            timeout=120,
        )
        return output_path
```

- [ ] **步骤 4: 创建 app/processors/image_to_pdf.py**

```python
from PIL import Image
from app.processors.base import FileProcessor


class ImageToPdfProcessor(FileProcessor):
    async def process(self, input_path: str, output_path: str) -> str:
        image = Image.open(input_path)
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        image.save(output_path, "PDF")
        return output_path
```

- [ ] **步骤 5: 创建 app/api/tools.py**

```python
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from app.config import get_settings
from app.models.user import User
from app.utils.dependencies import get_current_user
from app.processors.pdf_to_word import PdfToWordProcessor
from app.processors.word_to_pdf import WordToPdfProcessor
from app.processors.image_to_pdf import ImageToPdfProcessor

settings = get_settings()
router = APIRouter(prefix="/api/tools", tags=["tools"])


PROCESSORS = {
    "pdf-to-word": PdfToWordProcessor(),
    "word-to-pdf": WordToPdfProcessor(),
    "image-to-pdf": ImageToPdfProcessor(),
}

OUTPUT_EXT = {
    "pdf-to-word": ".docx",
    "word-to-pdf": ".pdf",
    "image-to-pdf": ".pdf",
}


async def _process_file(
    processor_name: str,
    file: UploadFile,
    current_user: User,
    allowed_extensions: list[str],
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

    temp_dir = os.path.join(settings.upload_dir, "temp")
    os.makedirs(temp_dir, exist_ok=True)

    uid = uuid.uuid4().hex
    input_path = os.path.join(temp_dir, f"{uid}_{file.filename}")
    output_name = f"{uid}_output{OUTPUT_EXT[processor_name]}"
    output_path = os.path.join(temp_dir, output_name)

    contents = await file.read()
    with open(input_path, "wb") as f:
        f.write(contents)

    try:
        processor = PROCESSORS[processor_name]
        await processor.process(input_path, output_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")
    finally:
        if os.path.exists(input_path):
            os.remove(input_path)

    return FileResponse(output_path, filename=f"converted{OUTPUT_EXT[processor_name]}")


@router.post("/pdf-to-word")
async def pdf_to_word(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    return await _process_file("pdf-to-word", file, current_user, [".pdf"])


@router.post("/word-to-pdf")
async def word_to_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    return await _process_file("word-to-pdf", file, current_user, [".docx", ".doc"])


@router.post("/image-to-pdf")
async def image_to_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    return await _process_file("image-to-pdf", file, current_user, [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"])


@router.get("/list")
async def list_tools():
    return [
        {"id": "password-generator", "name": "密码生成器", "category": "文本工具", "type": "frontend", "icon": "Lock"},
        {"id": "json-formatter", "name": "JSON格式化", "category": "文本工具", "type": "frontend", "icon": "Operation"},
        {"id": "base64", "name": "Base64编解码", "category": "编码工具", "type": "frontend", "icon": "Switch"},
        {"id": "url-codec", "name": "URL编解码", "category": "编码工具", "type": "frontend", "icon": "Link"},
        {"id": "timestamp", "name": "时间戳转换", "category": "时间工具", "type": "frontend", "icon": "Timer"},
        {"id": "regex", "name": "正则测试", "category": "开发工具", "type": "frontend", "icon": "Search"},
        {"id": "pdf-to-word", "name": "PDF转Word", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "word-to-pdf", "name": "Word转PDF", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "image-to-pdf", "name": "图片转PDF", "category": "文件转换", "type": "backend", "icon": "Picture"},
    ]
```

- [ ] **步骤 6: 提交**

```bash
git add backend/app/processors/ backend/app/api/tools.py
git commit -m "feat: add tool API with PDF/Word/Image processors"
```

---

## 阶段三：前端应用

### 任务 13: 前端项目初始化

**文件：**
- 创建：`frontend/package.json`
- 创建：`frontend/vite.config.js`
- 创建：`frontend/index.html`
- 创建：`frontend/src/main.js`
- 创建：`frontend/src/api/index.js`

- [ ] **步骤 1: 创建 frontend/package.json**

```json
{
  "name": "biztoolbox-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.5.0",
    "vue-router": "^4.4.0",
    "pinia": "^2.2.0",
    "element-plus": "^2.8.0",
    "@element-plus/icons-vue": "^2.3.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.1.0",
    "vite": "^5.4.0"
  }
}
```

- [ ] **步骤 2: 创建 frontend/vite.config.js**

```javascript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **步骤 3: 创建 frontend/index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BizToolbox - 公司工具平台</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

- [ ] **步骤 4: 创建 frontend/src/main.js**

```javascript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.mount('#app')
```

- [ ] **步骤 5: 创建 frontend/src/api/index.js**

```javascript
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api

export const authAPI = {
  getAuthUrl: () => api.get('/auth/dingtalk'),
  callback: (code) => api.get('/auth/callback', { params: { code } }),
  getMe: () => api.get('/auth/me'),
  logout: () => api.post('/auth/logout'),
}

export const toolsAPI = {
  getList: () => api.get('/tools/list'),
  pdfToWord: (file) => { const fd = new FormData(); fd.append('file', file); return api.post('/tools/pdf-to-word', fd, { responseType: 'blob' }) },
  wordToPdf: (file) => { const fd = new FormData(); fd.append('file', file); return api.post('/tools/word-to-pdf', fd, { responseType: 'blob' }) },
  imageToPdf: (file) => { const fd = new FormData(); fd.append('file', file); return api.post('/tools/image-to-pdf', fd, { responseType: 'blob' }) },
}

export const softwareAPI = {
  getList: (category) => api.get('/software', { params: { category } }),
  getDetail: (id) => api.get(`/software/${id}`),
  getDownloadUrl: (id) => `/api/software/${id}/download`,
  create: (formData) => api.post('/software', formData),
  update: (id, formData) => api.put(`/software/${id}`, formData),
  delete: (id) => api.delete(`/software/${id}`),
}

export const sharedToolsAPI = {
  getList: (category) => api.get('/shared-tools', { params: { category } }),
  getMy: () => api.get('/shared-tools/my'),
  getDownloadUrl: (id) => `/api/shared-tools/${id}/download`,
  upload: (formData) => api.post('/shared-tools', formData),
  getPending: () => api.get('/shared-tools/pending'),
  approve: (id) => api.post(`/shared-tools/${id}/approve`),
  reject: (id, reason) => api.post(`/shared-tools/${id}/reject`, { reason }),
}

export const categoriesAPI = {
  getList: (type) => api.get('/categories', { params: { type } }),
  create: (data) => api.post('/categories', data),
  update: (id, data) => api.put(`/categories/${id}`, data),
  delete: (id) => api.delete(`/categories/${id}`),
}

export const usersAPI = {
  getList: () => api.get('/users'),
  toggleAdmin: (id, isAdmin) => api.put(`/users/${id}/admin`, { is_admin: isAdmin }),
}
```

- [ ] **步骤 6: 提交**

```bash
git add frontend/
git commit -m "feat: initialize Vue 3 frontend with API client"
```

---

### 任务 14: 路由与认证状态

**文件：**
- 创建：`frontend/src/router/index.js`
- 创建：`frontend/src/stores/auth.js`
- 创建：`frontend/src/stores/user.js`
- 创建：`frontend/src/utils/auth.js`
- 创建：`frontend/src/App.vue`

- [ ] **步骤 1: 创建 frontend/src/utils/auth.js**

```javascript
export function getToken() {
  return localStorage.getItem('token')
}

export function setToken(token) {
  localStorage.setItem('token', token)
}

export function removeToken() {
  localStorage.removeItem('token')
}

export function getUser() {
  try {
    const raw = localStorage.getItem('user')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function setUser(user) {
  localStorage.setItem('user', JSON.stringify(user))
}

export function removeUser() {
  localStorage.removeItem('user')
}
```

- [ ] **步骤 2: 创建 frontend/src/stores/auth.js**

```javascript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI } from '../api'
import { getToken, setToken, removeToken, getUser, setUser, removeUser } from '../utils/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(getToken())
  const user = ref(getUser())
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.is_admin ?? false)

  async function loginWithDingTalk(code) {
    const { data } = await authAPI.callback(code)
    token.value = data.token
    user.value = data.user
    setToken(data.token)
    setUser(data.user)
  }

  async function fetchUser() {
    try {
      const { data } = await authAPI.getMe()
      user.value = data
      setUser(data)
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    removeToken()
    removeUser()
  }

  async function getDingTalkAuthUrl() {
    const { data } = await authAPI.getAuthUrl()
    return data.auth_url
  }

  return { token, user, isLoggedIn, isAdmin, loginWithDingTalk, fetchUser, logout, getDingTalkAuthUrl }
})
```

- [ ] **步骤 3: 创建 frontend/src/router/index.js**

```javascript
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/',
    component: () => import('../views/Home.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/login',
    component: () => import('../views/Login.vue'),
  },
  {
    path: '/auth/callback',
    component: () => import('../views/AuthCallback.vue'),
  },
  {
    path: '/tools',
    component: () => import('../views/Tools.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/software',
    component: () => import('../views/Software.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/shared-tools',
    component: () => import('../views/SharedTools.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/upload-tool',
    component: () => import('../views/UploadTool.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/admin/software',
    component: () => import('../views/admin/SoftwareManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/review',
    component: () => import('../views/admin/ReviewTools.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/categories',
    component: () => import('../views/admin/CategoryManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/admin/users',
    component: () => import('../views/admin/UserManage.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return next('/login')
  }
  if (to.meta.requiresAdmin && !auth.isAdmin) {
    return next('/')
  }
  next()
})

export default router
```

- [ ] **步骤 4: 创建 frontend/src/App.vue**

```vue
<template>
  <router-view />
</template>
```

- [ ] **步骤 5: 提交**

```bash
git add frontend/src/router/ frontend/src/stores/ frontend/src/utils/ frontend/src/App.vue
git commit -m "feat: add router, auth store, and navigation guards"
```

---

### 任务 15: 应用布局与导航

**文件：**
- 创建：`frontend/src/components/AppLayout.vue`

- [ ] **步骤 1: 创建 frontend/src/components/AppLayout.vue**

```vue
<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-left">
        <h2 class="app-title" @click="$router.push('/')">BizToolbox</h2>
        <el-menu
          mode="horizontal"
          :default-active="activeMenu"
          :ellipsis="false"
          router
        >
          <el-menu-item index="/">首页</el-menu-item>
          <el-menu-item index="/tools">在线工具</el-menu-item>
          <el-menu-item index="/software">软件下载</el-menu-item>
          <el-menu-item index="/shared-tools">工具分享</el-menu-item>
          <el-sub-menu v-if="auth.isAdmin" index="admin">
            <template #title>后台管理</template>
            <el-menu-item index="/admin/software">软件管理</el-menu-item>
            <el-menu-item index="/admin/review">审核管理</el-menu-item>
            <el-menu-item index="/admin/categories">分类管理</el-menu-item>
            <el-menu-item index="/admin/users">用户管理</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </div>
      <div class="header-right">
        <el-avatar :src="auth.user?.avatar" :size="32" />
        <span class="username">{{ auth.user?.username }}</span>
        <el-button text @click="handleLogout">退出</el-button>
      </div>
    </el-header>
    <el-main class="app-main">
      <slot />
    </el-main>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const activeMenu = computed(() => {
  const path = route.path
  if (path.startsWith('/admin')) return 'admin'
  return path
})

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.app-container { min-height: 100vh; }
.app-header { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid #e4e7ed; padding: 0 20px; }
.header-left { display: flex; align-items: center; gap: 20px; }
.app-title { cursor: pointer; margin: 0; white-space: nowrap; color: #409eff; }
.header-right { display: flex; align-items: center; gap: 10px; }
.username { font-size: 14px; }
.app-main { background: #f5f7fa; min-height: calc(100vh - 60px); padding: 20px; }
</style>
```

- [ ] **步骤 2: 提交**

```bash
git add frontend/src/components/AppLayout.vue
git commit -m "feat: add app layout component with navigation"
```

---

### 任务 16: 登录与回调页面

**文件：**
- 创建：`frontend/src/views/Login.vue`
- 创建：`frontend/src/views/AuthCallback.vue`
- 创建：`frontend/src/views/Home.vue`

- [ ] **步骤 1: 创建 frontend/src/views/Login.vue**

```vue
<template>
  <div class="login-page">
    <div class="login-card">
      <h1>BizToolbox</h1>
      <p class="subtitle">公司内部工具平台</p>
      <el-button type="primary" size="large" @click="handleLogin" :loading="loading">
        钉钉登录
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const loading = ref(false)

async function handleLogin() {
  loading.value = true
  try {
    const url = await auth.getDingTalkAuthUrl()
    window.location.href = url
  } finally {
    loading.value = false
  }
}

if (auth.isLoggedIn) {
  router.replace('/')
}
</script>

<style scoped>
.login-page { display: flex; align-items: center; justify-content: center; min-height: 100vh; background: #f0f2f5; }
.login-card { text-align: center; padding: 60px; background: #fff; border-radius: 8px; box-shadow: 0 2px 12px rgba(0,0,0,0.1); }
.login-card h1 { font-size: 32px; margin-bottom: 8px; color: #409eff; }
.subtitle { color: #909399; margin-bottom: 32px; }
</style>
```

- [ ] **步骤 2: 创建 frontend/src/views/AuthCallback.vue**

```vue
<template>
  <div class="callback-page">
    <el-result icon="success" title="登录成功" sub-title="正在跳转...">
      <template #extra>
        <el-button type="primary" @click="$router.push('/')">进入平台</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

onMounted(async () => {
  const code = route.query.code
  if (!code) {
    ElMessage.error('缺少登录授权码')
    router.replace('/login')
    return
  }
  try {
    await auth.loginWithDingTalk(code)
  } catch (e) {
    ElMessage.error('钉钉登录失败: ' + (e.response?.data?.detail || e.message))
    router.replace('/login')
  }
})
</script>

<style scoped>
.callback-page { display: flex; align-items: center; justify-content: center; min-height: 100vh; }
</style>
```

- [ ] **步骤 3: 创建 frontend/src/views/Home.vue**

```vue
<template>
  <AppLayout>
    <div class="home-page">
      <h2>欢迎使用 BizToolbox</h2>
      <p class="desc">公司内部工具平台，提供在线工具、软件下载和工具分享</p>
      <el-row :gutter="20" style="margin-top: 30px">
        <el-col :span="8">
          <el-card shadow="hover" @click="$router.push('/tools')" class="nav-card">
            <el-icon :size="40" color="#409eff"><Tools /></el-icon>
            <h3>在线工具</h3>
            <p>JSON格式化、密码生成、PDF转换等实用工具</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover" @click="$router.push('/software')" class="nav-card">
            <el-icon :size="40" color="#67c23a"><Download /></el-icon>
            <h3>软件下载</h3>
            <p>公司授权软件、专业工具、开源软件库</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover" @click="$router.push('/shared-tools')" class="nav-card">
            <el-icon :size="40" color="#e6a23c"><Share /></el-icon>
            <h3>工具分享</h3>
            <p>员工自制工具分享，管理员审核后上架</p>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </AppLayout>
</template>

<script setup>
import AppLayout from '../components/AppLayout.vue'
</script>

<style scoped>
.home-page { max-width: 900px; margin: 0 auto; }
.home-page h2 { font-size: 24px; margin-bottom: 8px; }
.desc { color: #909399; font-size: 14px; }
.nav-card { cursor: pointer; text-align: center; padding: 20px; }
.nav-card h3 { margin: 16px 0 8px; }
.nav-card p { color: #909399; font-size: 13px; }
</style>
```

- [ ] **步骤 4: 提交**

```bash
git add frontend/src/views/Login.vue frontend/src/views/AuthCallback.vue frontend/src/views/Home.vue
git commit -m "feat: add login, auth callback, and home pages"
```

---

### 任务 17: 在线工具页面

**文件：**
- 创建：`frontend/src/views/Tools.vue`
- 创建：`frontend/src/views/tools/PasswordGenerator.vue`
- 创建：`frontend/src/views/tools/JsonFormatter.vue`
- 创建：`frontend/src/views/tools/Base64Tool.vue`
- 创建：`frontend/src/views/tools/UrlCodec.vue`
- 创建：`frontend/src/views/tools/TimestampConverter.vue`
- 创建：`frontend/src/views/tools/RegexTester.vue`
- 创建：`frontend/src/views/tools/PdfToWord.vue`
- 创建：`frontend/src/views/tools/WordToPdf.vue`
- 创建：`frontend/src/views/tools/ImageToPdf.vue`

- [ ] **步骤 1: 创建 frontend/src/views/Tools.vue**

```vue
<template>
  <AppLayout>
    <div class="tools-page">
      <h2>在线工具</h2>
      <el-tabs v-model="activeCategory" type="card">
        <el-tab-pane v-for="cat in categories" :key="cat" :label="cat" :name="cat">
          <el-row :gutter="16">
            <el-col v-for="tool in toolsByCategory[cat]" :key="tool.id" :span="8" style="margin-bottom: 16px">
              <el-card shadow="hover" @click="selectTool(tool)" class="tool-card">
                <div class="tool-info">
                  <el-icon :size="24"><component :is="tool.icon" /></el-icon>
                  <span class="tool-name">{{ tool.name }}</span>
                </div>
                <p class="tool-desc">{{ toolDesc(tool) }}</p>
              </el-card>
            </el-col>
          </el-row>
        </el-tab-pane>
      </el-tabs>

      <el-dialog v-model="dialogVisible" :title="currentTool?.name" width="600px" destroy-on-close>
        <KeepAlive>
          <component
            v-if="currentTool"
            :is="toolComponent"
            :key="currentTool.id"
          />
        </KeepAlive>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, computed, shallowRef } from 'vue'
import AppLayout from '../components/AppLayout.vue'
import PasswordGenerator from './tools/PasswordGenerator.vue'
import JsonFormatter from './tools/JsonFormatter.vue'
import Base64Tool from './tools/Base64Tool.vue'
import UrlCodec from './tools/UrlCodec.vue'
import TimestampConverter from './tools/TimestampConverter.vue'
import RegexTester from './tools/RegexTester.vue'
import PdfToWord from './tools/PdfToWord.vue'
import WordToPdf from './tools/WordToPdf.vue'
import ImageToPdf from './tools/ImageToPdf.vue'

const tools = [
  { id: 'password-generator', name: '密码生成器', category: '文本工具', icon: 'Lock', comp: PasswordGenerator, desc: '生成随机安全密码' },
  { id: 'json-formatter', name: 'JSON格式化', category: '文本工具', icon: 'Operation', comp: JsonFormatter, desc: 'JSON美化、压缩与校验' },
  { id: 'base64', name: 'Base64编解码', category: '编码工具', icon: 'Switch', comp: Base64Tool, desc: '文本与Base64互转' },
  { id: 'url-codec', name: 'URL编解码', category: '编码工具', icon: 'Link', comp: UrlCodec, desc: 'URL编码与解码' },
  { id: 'timestamp', name: '时间戳转换', category: '时间工具', icon: 'Timer', comp: TimestampConverter, desc: '时间戳与日期互转' },
  { id: 'regex', name: '正则测试', category: '开发工具', icon: 'Search', comp: RegexTester, desc: '正则表达式在线测试' },
  { id: 'pdf-to-word', name: 'PDF转Word', category: '文件转换', icon: 'Document', comp: PdfToWord, desc: '上传PDF转换为Word文档' },
  { id: 'word-to-pdf', name: 'Word转PDF', category: '文件转换', icon: 'Document', comp: WordToPdf, desc: '上传Word转换为PDF' },
  { id: 'image-to-pdf', name: '图片转PDF', category: '文件转换', icon: 'Picture', comp: ImageToPdf, desc: '上传图片转换为PDF' },
]

const categories = computed(() => [...new Set(tools.map((t) => t.category))])
const toolsByCategory = computed(() => {
  const map = {}
  for (const cat of categories.value) {
    map[cat] = tools.filter((t) => t.category === cat)
  }
  return map
})
const activeCategory = ref(categories.value[0])

const dialogVisible = ref(false)
const currentTool = ref(null)
const toolComponent = shallowRef(null)

function selectTool(tool) {
  currentTool.value = tool
  toolComponent.value = tool.comp
  dialogVisible.value = true
}
function toolDesc(tool) { return tool.desc }
</script>

<style scoped>
.tools-page h2 { margin-bottom: 16px; }
.tool-card { cursor: pointer; }
.tool-info { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
.tool-name { font-size: 15px; font-weight: 500; }
.tool-desc { color: #909399; font-size: 13px; margin: 0; }
</style>
```

- [ ] **步骤 2: 创建 frontend/src/views/tools/PasswordGenerator.vue**

```vue
<template>
  <div>
    <el-form label-width="100px">
      <el-form-item label="密码长度">
        <el-input-number v-model="length" :min="4" :max="64" />
      </el-form-item>
      <el-form-item label="包含字符">
        <el-checkbox v-model="uppercase" :disabled="!hasAny">大写字母</el-checkbox>
        <el-checkbox v-model="lowercase" :disabled="!hasAny">小写字母</el-checkbox>
        <el-checkbox v-model="numbers" :disabled="!hasAny">数字</el-checkbox>
        <el-checkbox v-model="symbols" :disabled="!hasAny">特殊字符</el-checkbox>
      </el-form-item>
      <el-form-item label="">
        <el-button type="primary" @click="generate">生成密码</el-button>
        <el-button @click="copy" :disabled="!password">复制</el-button>
      </el-form-item>
      <el-form-item v-if="password" label="生成结果">
        <el-input v-model="password" readonly size="large" />
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'

const length = ref(16)
const uppercase = ref(true)
const lowercase = ref(true)
const numbers = ref(true)
const symbols = ref(false)
const password = ref('')

const hasAny = computed(() => uppercase.value || lowercase.value || numbers.value || symbols.value)

function generate() {
  if (!hasAny.value) {
    ElMessage.warning('请至少选择一种字符类型')
    return
  }
  const chars = []
  if (uppercase.value) chars.push('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
  if (lowercase.value) chars.push('abcdefghijklmnopqrstuvwxyz')
  if (numbers.value) chars.push('0123456789')
  if (symbols.value) chars.push('!@#$%^&*()_+-=[]{}|;:,.<>?')
  const all = chars.join('')
  let result = ''
  for (let i = 0; i < length.value; i++) {
    result += all[Math.floor(Math.random() * all.length)]
  }
  password.value = result
}

async function copy() {
  await navigator.clipboard.writeText(password.value)
  ElMessage.success('已复制')
}
</script>
```

- [ ] **步骤 3: 创建 frontend/src/views/tools/JsonFormatter.vue**

```vue
<template>
  <div>
    <el-input v-model="input" type="textarea" :rows="8" placeholder="请输入JSON文本" />
    <div style="margin-top: 12px; display: flex; gap: 8px">
      <el-button type="primary" @click="format">格式化</el-button>
      <el-button @click="compress">压缩</el-button>
      <el-button @click="validate">校验</el-button>
    </div>
    <el-input v-if="output !== null" type="textarea" :rows="8" :model-value="output" readonly style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const input = ref('')
const output = ref(null)

function format() {
  try {
    output.value = JSON.stringify(JSON.parse(input.value), null, 2)
  } catch {
    ElMessage.error('JSON格式无效')
  }
}

function compress() {
  try {
    output.value = JSON.stringify(JSON.parse(input.value))
  } catch {
    ElMessage.error('JSON格式无效')
  }
}

function validate() {
  try {
    JSON.parse(input.value)
    output.value = null
    ElMessage.success('JSON格式有效')
  } catch {
    ElMessage.error('JSON格式无效')
  }
}
</script>
```

- [ ] **步骤 4: 创建 frontend/src/views/tools/Base64Tool.vue**

```vue
<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="encode">编码(Encode)</el-radio>
      <el-radio value="decode">解码(Decode)</el-radio>
    </el-radio-group>
    <el-input v-model="input" type="textarea" :rows="5" :placeholder="mode === 'encode' ? '输入文本' : '输入Base64字符串'" />
    <el-button type="primary" @click="convert" style="margin-top: 12px">转换</el-button>
    <el-input v-if="output" type="textarea" :rows="5" :model-value="output" readonly style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const mode = ref('encode')
const input = ref('')
const output = ref('')

function convert() {
  try {
    if (mode.value === 'encode') {
      output.value = btoa(unescape(encodeURIComponent(input.value)))
    } else {
      output.value = decodeURIComponent(escape(atob(input.value)))
    }
  } catch {
    ElMessage.error('输入内容无效')
  }
}
</script>
```

- [ ] **步骤 5: 创建 frontend/src/views/tools/UrlCodec.vue**

```vue
<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="encode">编码(Encode)</el-radio>
      <el-radio value="decode">解码(Decode)</el-radio>
    </el-radio-group>
    <el-input v-model="input" type="textarea" :rows="5" :placeholder="mode === 'encode' ? '输入URL或文本' : '输入编码后的URL'" />
    <el-button type="primary" @click="convert" style="margin-top: 12px">转换</el-button>
    <el-input v-if="output" type="textarea" :rows="5" :model-value="output" readonly style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref } from 'vue'

const mode = ref('encode')
const input = ref('')
const output = ref('')

function convert() {
  output.value = mode.value === 'encode' ? encodeURIComponent(input.value) : decodeURIComponent(input.value)
}
</script>
```

- [ ] **步骤 6: 创建 frontend/src/views/tools/TimestampConverter.vue**

```vue
<template>
  <div>
    <el-radio-group v-model="mode" style="margin-bottom: 12px">
      <el-radio value="to-date">时间戳→日期</el-radio>
      <el-radio value="to-ts">日期→时间戳</el-radio>
    </el-radio-group>
    <template v-if="mode === 'to-date'">
      <el-input v-model="tsInput" placeholder="输入时间戳（秒或毫秒）" />
      <el-button type="primary" @click="tsToDate" style="margin-top: 12px">转换</el-button>
      <el-input v-if="result" :model-value="result" readonly style="margin-top: 12px" />
    </template>
    <template v-else>
      <el-date-picker v-model="dateInput" type="datetime" placeholder="选择日期时间" style="width: 100%" />
      <el-button type="primary" @click="dateToTs" style="margin-top: 12px">转换</el-button>
      <el-input v-if="result" :model-value="result" readonly style="margin-top: 12px" />
    </template>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const mode = ref('to-date')
const tsInput = ref('')
const dateInput = ref(null)
const result = ref('')

function tsToDate() {
  const ts = parseInt(tsInput.value)
  if (isNaN(ts)) return
  const ms = ts > 9999999999 ? ts : ts * 1000
  result.value = new Date(ms).toLocaleString('zh-CN')
}

function dateToTs() {
  if (!dateInput.value) return
  const d = new Date(dateInput.value)
  result.value = `${Math.floor(d.getTime() / 1000)} (秒)`
}
</script>
```

- [ ] **步骤 7: 创建 frontend/src/views/tools/RegexTester.vue**

```vue
<template>
  <div>
    <el-input v-model="regex" placeholder="/正则表达式/标志" style="margin-bottom: 12px" />
    <el-input v-model="text" type="textarea" :rows="5" placeholder="输入测试文本" style="margin-bottom: 12px" />
    <el-button type="primary" @click="test">测试</el-button>
    <div v-if="results.length" style="margin-top: 12px">
      <p>{{ results.length }} 个匹配</p>
      <el-tag v-for="(r, i) in results" :key="i" style="margin-right: 4px; margin-bottom: 4px">{{ r }}</el-tag>
    </div>
    <el-alert v-if="error" :title="error" type="error" style="margin-top: 12px" />
  </div>
</template>

<script setup>
import { ref } from 'vue'

const regex = ref('')
const text = ref('')
const results = ref([])
const error = ref('')

function test() {
  error.value = ''
  results.value = []
  try {
    const match = regex.value.match(/^\/(.+)\/([gimsu]*)$/)
    if (!match) { error.value = '格式错误，请使用 /pattern/flags 格式'; return }
    const re = new RegExp(match[1], match[2])
    const found = text.value.match(re)
    if (found) results.value = match[2]?.includes('g') ? [...found] : [found[0]]
  } catch (e) {
    error.value = '正则语法错误: ' + e.message
  }
}
</script>
```

- [ ] **步骤 8: 创建 frontend/src/views/tools/PdfToWord.vue**

```vue
<template>
  <div>
    <el-upload :auto-upload="false" :limit="1" :on-change="(f) => file = f.raw" :on-remove="() => file = null" accept=".pdf">
      <el-button type="primary">选择PDF文件</el-button>
    </el-upload>
    <el-button type="success" @click="convert" :loading="loading" :disabled="!file" style="margin-top: 12px">转换</el-button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { toolsAPI } from '../../api'
import { ElMessage } from 'element-plus'

const file = ref(null)
const loading = ref(false)

async function convert() {
  loading.value = true
  try {
    const { data } = await toolsAPI.pdfToWord(file.value)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url; a.download = 'converted.docx'; a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('转换完成')
  } catch (e) { ElMessage.error('转换失败') }
  finally { loading.value = false }
}
</script>
```

- [ ] **步骤 9: 创建 frontend/src/views/tools/WordToPdf.vue**

```vue
<template>
  <div>
    <el-upload :auto-upload="false" :limit="1" :on-change="(f) => file = f.raw" :on-remove="() => file = null" accept=".docx,.doc">
      <el-button type="primary">选择Word文件</el-button>
    </el-upload>
    <el-button type="success" @click="convert" :loading="loading" :disabled="!file" style="margin-top: 12px">转换</el-button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { toolsAPI } from '../../api'
import { ElMessage } from 'element-plus'

const file = ref(null)
const loading = ref(false)

async function convert() {
  loading.value = true
  try {
    const { data } = await toolsAPI.wordToPdf(file.value)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url; a.download = 'converted.pdf'; a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('转换完成')
  } catch (e) { ElMessage.error('转换失败') }
  finally { loading.value = false }
}
</script>
```

- [ ] **步骤 10: 创建 frontend/src/views/tools/ImageToPdf.vue**

```vue
<template>
  <div>
    <el-upload :auto-upload="false" :limit="1" :on-change="(f) => file = f.raw" :on-remove="() => file = null" accept=".jpg,.jpeg,.png,.bmp,.gif,.webp">
      <el-button type="primary">选择图片文件</el-button>
    </el-upload>
    <el-button type="success" @click="convert" :loading="loading" :disabled="!file" style="margin-top: 12px">转换</el-button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { toolsAPI } from '../../api'
import { ElMessage } from 'element-plus'

const file = ref(null)
const loading = ref(false)

async function convert() {
  loading.value = true
  try {
    const { data } = await toolsAPI.imageToPdf(file.value)
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url; a.download = 'converted.pdf'; a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('转换完成')
  } catch (e) { ElMessage.error('转换失败') }
  finally { loading.value = false }
}
</script>
```

- [ ] **步骤 11: 提交**

```bash
git add frontend/src/views/Tools.vue frontend/src/views/tools/
git commit -m "feat: add online tools page with all tool components"
```

---

### 任务 18: 软件下载页面

**文件：**
- 创建：`frontend/src/views/Software.vue`
- 修改：`frontend/src/api/index.js` (已包含 API)

- [ ] **步骤 1: 创建 frontend/src/views/Software.vue**

```vue
<template>
  <AppLayout>
    <div class="software-page">
      <h2>软件下载</h2>
      <el-tabs v-model="activeCategory" @tab-change="fetchList">
        <el-tab-pane label="全部" name="" />
        <el-tab-pane v-for="cat in categories" :key="cat" :label="cat" :name="cat" />
      </el-tabs>
      <el-table :data="list" stripe style="width: 100%">
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="os_type" label="系统" width="90" />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="download(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareAPI, categoriesAPI } from '../api'
import AppLayout from '../components/AppLayout.vue'

const list = ref([])
const categories = ref([])
const activeCategory = ref('')

onMounted(async () => {
  const [catRes] = await Promise.allSettled([
    categoriesAPI.getList('software'),
  ])
  if (catRes.status === 'fulfilled') {
    categories.value = catRes.value.data.map((c) => c.name)
  }
  await fetchList()
})

async function fetchList() {
  const { data } = await softwareAPI.getList(activeCategory.value || undefined)
  list.value = data
}

function download(row) {
  const token = localStorage.getItem('token')
  const url = softwareAPI.getDownloadUrl(row.id)
  const a = document.createElement('a')
  a.href = url
  a.download = ''
  a.click()
}
</script>

<style scoped>
.software-page h2 { margin-bottom: 16px; }
</style>
```

- [ ] **步骤 2: 提交**

```bash
git add frontend/src/views/Software.vue
git commit -m "feat: add software download page"
```

---

### 任务 19: 工具分享页面 + 上传页面

**文件：**
- 创建：`frontend/src/views/SharedTools.vue`
- 创建：`frontend/src/views/UploadTool.vue`

- [ ] **步骤 1: 创建 frontend/src/views/SharedTools.vue**

```vue
<template>
  <AppLayout>
    <div class="shared-page">
      <div class="page-header">
        <h2>工具分享</h2>
        <el-button type="primary" @click="$router.push('/upload-tool')">上传工具</el-button>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column prop="os_type" label="系统" width="90" />
        <el-table-column label="文件大小" width="100">
          <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button type="primary" size="small" @click="download(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { sharedToolsAPI } from '../api'
import AppLayout from '../components/AppLayout.vue'

const list = ref([])

onMounted(async () => {
  const { data } = await sharedToolsAPI.getList()
  list.value = data
})

function download(row) {
  const token = localStorage.getItem('token')
  const url = sharedToolsAPI.getDownloadUrl(row.id)
  const a = document.createElement('a')
  a.href = url
  a.click()
}

function formatSize(bytes) {
  if (!bytes) return '-'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let size = bytes
  while (size >= 1024 && i < units.length - 1) { size /= 1024; i++ }
  return `${size.toFixed(1)} ${units[i]}`
}
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-header h2 { margin: 0; }
</style>
```

- [ ] **步骤 2: 创建 frontend/src/views/UploadTool.vue**

```vue
<template>
  <AppLayout>
    <div class="upload-page">
      <h2>上传工具</h2>
      <el-card style="max-width: 600px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="工具名称" required>
            <el-input v-model="form.name" placeholder="请输入工具名称" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="form.description" type="textarea" :rows="3" placeholder="工具描述和使用说明" />
          </el-form-item>
          <el-form-item label="分类" required>
            <el-select v-model="form.category" placeholder="选择分类">
              <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
            </el-select>
          </el-form-item>
          <el-form-item label="适用系统">
            <el-select v-model="form.os_type" placeholder="选择系统">
              <el-option label="Windows" value="Windows" />
              <el-option label="Mac" value="Mac" />
              <el-option label="Linux" value="Linux" />
              <el-option label="跨平台" value="跨平台" />
            </el-select>
          </el-form-item>
          <el-form-item label="文件" required>
            <el-upload
              :auto-upload="false"
              :limit="1"
              :on-change="handleFileChange"
              :on-remove="() => file = null"
            >
              <el-button type="primary">选择文件</el-button>
              <template #tip><div class="el-upload__tip">支持 .exe .zip .rar .py .sh .bat 等</div></template>
            </el-upload>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="submit" :loading="submitting">提交审核</el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { sharedToolsAPI, categoriesAPI } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const router = useRouter()
const categories = ref([])
const file = ref(null)
const submitting = ref(false)
const form = ref({ name: '', description: '', category: '', os_type: '' })

onMounted(async () => {
  try {
    const { data } = await categoriesAPI.getList('shared_tool')
    categories.value = data.map((c) => c.name)
  } catch {}
})

function handleFileChange(uploadFile) {
  file.value = uploadFile.raw
}

async function submit() {
  if (!form.value.name || !form.value.category || !file.value) {
    ElMessage.warning('请填写必填项')
    return
  }
  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('name', form.value.name)
    fd.append('description', form.value.description)
    fd.append('category', form.value.category)
    fd.append('os_type', form.value.os_type)
    fd.append('file', file.value)
    await sharedToolsAPI.upload(fd)
    ElMessage.success('上传成功，等待管理员审核')
    router.push('/shared-tools')
  } catch (e) {
    ElMessage.error('上传失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.upload-page h2 { margin-bottom: 16px; }
</style>
```

- [ ] **步骤 3: 提交**

```bash
git add frontend/src/views/SharedTools.vue frontend/src/views/UploadTool.vue
git commit -m "feat: add shared tools list and upload pages"
```

---

### 任务 20: 后台管理页面

**文件：**
- 创建：`frontend/src/views/admin/SoftwareManage.vue`
- 创建：`frontend/src/views/admin/ReviewTools.vue`
- 创建：`frontend/src/views/admin/CategoryManage.vue`
- 创建：`frontend/src/views/admin/UserManage.vue`

- [ ] **步骤 1: 创建 frontend/src/views/admin/SoftwareManage.vue**

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>软件管理</h2>
        <el-button type="primary" @click="openCreate">新增软件</el-button>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">{{ row.link_type === 'external' ? '外部链接' : '内部文件' }}</template>
        </el-table-column>
        <el-table-column label="下载次数" width="100">
          <template #default="{ row }">{{ row.download_count }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference><el-button size="small" type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-dialog v-model="dialogVisible" :title="editingId ? '编辑软件' : '新增软件'" width="500px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
          <el-form-item label="版本"><el-input v-model="form.version" /></el-form-item>
          <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
          <el-form-item label="分类" required><el-select v-model="form.category"><el-option v-for="c in categories" :key="c" :label="c" :value="c" /></el-select></el-form-item>
          <el-form-item label="系统"><el-select v-model="form.os_type"><el-option label="Windows" value="Windows" /><el-option label="Mac" value="Mac" /><el-option label="Linux" value="Linux" /><el-option label="跨平台" value="跨平台" /></el-select></el-form-item>
          <el-form-item label="类型" required><el-radio-group v-model="form.link_type"><el-radio value="external">外部链接</el-radio><el-radio value="internal">内部文件</el-radio></el-radio-group></el-form-item>
          <el-form-item v-if="form.link_type === 'external'" label="链接"><el-input v-model="form.download_url" /></el-form-item>
          <el-form-item v-else label="文件">
            <el-upload :auto-upload="false" :limit="1" :on-change="(f) => file = f.raw" :on-remove="() => file = null">
              <el-button type="primary">选择文件</el-button>
            </el-upload>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">保存</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareAPI, categoriesAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])
const categories = ref([])
const dialogVisible = ref(false)
const editingId = ref(null)
const file = ref(null)
const submitting = ref(false)
const form = ref({ name: '', version: '', description: '', category: '', os_type: '', link_type: 'external', download_url: '' })

onMounted(async () => {
  await fetchList()
  try { const { data } = await categoriesAPI.getList('software'); categories.value = data.map((c) => c.name) } catch {}
})

async function fetchList() { const { data } = await softwareAPI.getList(); list.value = data }

function openCreate() {
  editingId.value = null
  form.value = { name: '', version: '', description: '', category: '', os_type: '', link_type: 'external', download_url: '' }
  file.value = null
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  form.value = { name: row.name, version: row.version || '', description: row.description || '', category: row.category, os_type: row.os_type || '', link_type: row.link_type, download_url: row.download_url || '' }
  file.value = null
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!form.value.name || !form.value.category) { ElMessage.warning('请填写必填项'); return }
  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('name', form.value.name)
    fd.append('version', form.value.version)
    fd.append('description', form.value.description)
    fd.append('category', form.value.category)
    fd.append('os_type', form.value.os_type)
    fd.append('link_type', form.value.link_type)
    fd.append('download_url', form.value.download_url)
    if (file.value) fd.append('file', file.value)
    if (editingId.value) {
      await softwareAPI.update(editingId.value, fd)
      ElMessage.success('更新成功')
    } else {
      await softwareAPI.create(fd)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await fetchList()
  } catch (e) { ElMessage.error('操作失败') }
  finally { submitting.value = false }
}

async function handleDelete(id) {
  await softwareAPI.delete(id)
  ElMessage.success('已删除')
  await fetchList()
}
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-header h2 { margin: 0; }
</style>
```

- [ ] **步骤 2: 创建 frontend/src/views/admin/ReviewTools.vue**

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <h2>审核管理</h2>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="100" />
        <el-table-column label="上传时间" width="160">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="300">
          <template #default="{ row }">
            <el-button type="success" size="small" @click="approve(row.id)">通过</el-button>
            <el-popconfirm title="确定驳回？" @confirm="handleReject(row, reason)">
              <template #reference><el-button type="danger" size="small">驳回</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { sharedToolsAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const list = ref([])

onMounted(async () => {
  const { data } = await sharedToolsAPI.getPending()
  list.value = data
})

async function approve(id) {
  try {
    await sharedToolsAPI.approve(id)
    ElMessage.success('已审核通过')
    list.value = list.value.filter((t) => t.id !== id)
  } catch (e) { ElMessage.error('操作失败') }
}

async function handleReject(row) {
  try {
    const { value } = await ElMessageBox.prompt('请输入驳回原因', '驳回', { confirmButtonText: '确定', cancelButtonText: '取消' })
    if (value) {
      await sharedToolsAPI.reject(row.id, value)
      ElMessage.success('已驳回')
      list.value = list.value.filter((t) => t.id !== row.id)
    }
  } catch {}
}
</script>
```

- [ ] **步骤 3: 创建 frontend/src/views/admin/CategoryManage.vue**

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>分类管理</h2>
        <div>
          <el-select v-model="typeFilter" style="width: 150px; margin-right: 10px">
            <el-option label="软件分类" value="software" />
            <el-option label="分享工具分类" value="shared_tool" />
          </el-select>
          <el-button type="primary" @click="openCreate">新增分类</el-button>
        </div>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="type" label="类型" width="150" />
        <el-table-column prop="sort_order" label="排序" width="100" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除？" @confirm="handleDelete(row.id)">
              <template #reference><el-button size="small" type="danger">删除</el-button></template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-dialog v-model="dialogVisible" :title="editingId ? '编辑分类' : '新增分类'" width="400px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
          <el-form-item label="类型" required><el-select v-model="form.type"><el-option label="软件" value="software" /><el-option label="分享工具" value="shared_tool" /></el-select></el-form-item>
          <el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">保存</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { categoriesAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])
const typeFilter = ref('software')
const dialogVisible = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const form = ref({ name: '', type: 'software', sort_order: 0 })

onMounted(() => fetchList())
watch(typeFilter, () => fetchList())

async function fetchList() {
  const { data } = await categoriesAPI.getList(typeFilter.value)
  list.value = data
}

function openCreate() {
  editingId.value = null
  form.value = { name: '', type: typeFilter.value, sort_order: 0 }
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  form.value = { name: row.name, type: row.type, sort_order: row.sort_order }
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!form.value.name) { ElMessage.warning('请填写名称'); return }
  submitting.value = true
  try {
    if (editingId.value) {
      await categoriesAPI.update(editingId.value, form.value)
      ElMessage.success('更新成功')
    } else {
      await categoriesAPI.create(form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await fetchList()
  } catch { ElMessage.error('操作失败') }
  finally { submitting.value = false }
}

async function handleDelete(id) {
  await categoriesAPI.delete(id)
  ElMessage.success('已删除')
  await fetchList()
}
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-header h2 { margin: 0; }
</style>
```

- [ ] **步骤 4: 创建 frontend/src/views/admin/UserManage.vue**

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <h2>用户管理</h2>
      <el-table :data="list" stripe>
        <el-table-column prop="username" label="用户名" min-width="150" />
        <el-table-column prop="email" label="邮箱" min-width="200" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="row.is_admin ? 'danger' : 'info'">{{ row.is_admin ? '管理员' : '普通用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="160">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-popconfirm
              :title="row.is_admin ? '确定取消管理员？' : '确定设为管理员？'"
              @confirm="toggleAdmin(row)"
            >
              <template #reference>
                <el-button :type="row.is_admin ? 'warning' : 'primary'" size="small">
                  {{ row.is_admin ? '取消管理员' : '设为管理员' }}
                </el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { usersAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])

onMounted(async () => {
  const { data } = await usersAPI.getList()
  list.value = data
})

async function toggleAdmin(row) {
  try {
    await usersAPI.toggleAdmin(row.id, !row.is_admin)
    ElMessage.success('已更新')
    row.is_admin = !row.is_admin
  } catch (e) { ElMessage.error('操作失败') }
}
</script>
```

- [ ] **步骤 5: 提交**

```bash
git add frontend/src/views/admin/
git commit -m "feat: add admin management pages"
```

---

## 阶段四：整合与部署

### 任务 21: 最终整合与验证

**文件：**
- 更新：`backend/app/main.py`（已在任务11更新）
- 验证所有路由注册正确

- [ ] **步骤 1: 确认 main.py 包含所有路由**

`backend/app/main.py` 应包含所有六个路由注册：
- `auth.router`
- `tools.router`
- `software.router`
- `shared_tools.router`
- `categories.router`
- `users.router`

- [ ] **步骤 2: 安装后端依赖并验证**

```bash
cd backend && pip install -r requirements.txt && python -c "from app.main import app; print('OK')"
```

- [ ] **步骤 3: 安装前端依赖并构建**

```bash
cd frontend && npm install && npm run build
```

- [ ] **步骤 4: 提交**

```bash
git add .
git commit -m "chore: final integration and verification"
```

---

## 部署概要

### 生产环境部署步骤

1. 安装 PostgreSQL 并创建数据库 `biztoolbox`
2. 配置 `.env` 文件（钉钉AppKey、数据库连接等）
3. 安装 Python 依赖：`pip install -r backend/requirements.txt`
4. 启动后端：`uvicorn app.main:app --host 0.0.0.0 --port 8000`
5. 构建前端：`cd frontend && npm run build`
6. 配置 Nginx 指向前端 `dist/` 并代理 `/api` 到后端 8000 端口

### Nginx 配置示例

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location / {
        root /path/to/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    client_max_body_size 100m;
}
```
