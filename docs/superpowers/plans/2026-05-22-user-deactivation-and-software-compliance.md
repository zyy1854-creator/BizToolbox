# 用户停用与软件合规功能实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现用户停用功能（手工/自动停用，钉钉登录自动激活）、软件下载改名为软件中心、新增软件合规查询功能。

**Architecture:** 
- 后端：FastAPI + SQLAlchemy，新增数据库字段和模型，修改认证逻辑
- 前端：Vue 3 + Element Plus，新增页面和修改现有页面

**Tech Stack:** FastAPI, SQLAlchemy, Vue 3, Element Plus, Pinia

---

## Phase 1: 需求 2 - 软件下载改名为软件中心（最简单，快速完成）

### Task 1: 修改前端显示文字

**Files:**
- Modify: `frontend/src/components/AppLayout.vue:14`
- Modify: `frontend/src/views/Home.vue:17-18`
- Modify: `frontend/src/views/Software.vue:4`

- [ ] **Step 1: 修改 AppLayout.vue 菜单项**

```vue
<!-- 将第14行的 "软件下载" 改为 "软件中心" -->
<el-menu-item index="/software">软件中心</el-menu-item>
```

- [ ] **Step 2: 修改 Home.vue 首页卡片**

```vue
<!-- 将第17-18行的卡片标题改为软件中心 -->
<h3>软件中心</h3>
<p>公司授权软件、专业工具、开源软件库</p>
```

- [ ] **Step 3: 修改 Software.vue 页面标题**

```vue
<!-- 将第4行的标题改为软件中心 -->
<h2>软件中心</h2>
```

- [ ] **Step 4: 验证修改**

启动前端开发服务器：
```bash
cd frontend && npm run dev
```
检查菜单、首页卡片、软件页面标题是否都显示"软件中心"。

- [ ] **Step 5: 提交**

```bash
git add frontend/src/components/AppLayout.vue frontend/src/views/Home.vue frontend/src/views/Software.vue
git commit -m "refactor: 软件下载改名为软件中心"
```

---

## Phase 2: 需求 1 - 用户停用功能

### Task 2: 修改 User 数据模型

**Files:**
- Modify: `backend/app/models/user.py`
- Modify: `backend/app/schemas/user.py`

- [ ] **Step 1: 为 User 模型添加新字段**

修改 `backend/app/models/user.py`：

```python
from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dingtalk_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    username: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    avatar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # 新增：用户状态
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)  # 新增：最后登录时间
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

- [ ] **Step 2: 修改 UserOut Schema**

修改 `backend/app/schemas/user.py`，添加新字段：

```python
from pydantic import BaseModel, field_validator
from datetime import datetime


class UserOut(BaseModel):
    id: int
    dingtalk_id: str | None
    username: str
    email: str | None
    avatar: str | None
    is_admin: bool
    is_active: bool  # 新增
    last_login_at: datetime | None  # 新增
    created_at: datetime

    model_config = {"from_attributes": True}


class UserAdminUpdate(BaseModel):
    is_admin: bool


class UserActiveUpdate(BaseModel):  # 新增
    is_active: bool


class UserCreate(BaseModel):
    username: str
    password: str
    email: str | None = None
    is_admin: bool = False

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("密码至少需要8个字符")
        if not any(c.isalpha() for c in v):
            raise ValueError("密码必须包含字母")
        if not any(c.isdigit() for c in v):
            raise ValueError("密码必须包含数字")
        return v
```

- [ ] **Step 3: 提交模型修改**

```bash
git add backend/app/models/user.py backend/app/schemas/user.py
git commit -m "feat(user): 添加 is_active 和 last_login_at 字段"
```

### Task 3: 修改钉钉登录认证逻辑

**Files:**
- Modify: `backend/app/services/auth.py`

- [ ] **Step 1: 修改 authenticate_dingtalk_user 函数**

修改 `backend/app/services/auth.py`：

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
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

    now = datetime.now(timezone.utc)

    if user is None:
        # 新用户：创建并设置登录时间
        is_admin = (dingtalk_id == settings.initial_admin_dingtalk_id)
        user = User(
            dingtalk_id=dingtalk_id,
            username=username,
            email=email,
            avatar=avatar,
            is_admin=is_admin,
            is_active=True,
            last_login_at=now,
        )
        db.add(user)
    else:
        # 已有用户：钉钉登录成功自动激活，更新登录时间
        user.username = username
        user.is_active = True  # 钉钉登录成功自动激活
        user.last_login_at = now
        if email:
            user.email = email
        if avatar:
            user.avatar = avatar

    await db.commit()
    await db.refresh(user)

    jwt_token = create_access_token({"sub": str(user.id)})
    return user, jwt_token
```

- [ ] **Step 2: 提交认证修改**

```bash
git add backend/app/services/auth.py
git commit -m "feat(auth): 钉钉登录自动激活并记录登录时间"
```

### Task 4: 修改用户名密码登录逻辑

**Files:**
- Modify: `backend/app/api/auth.py`

- [ ] **Step 1: 在 login 端点添加状态检查和登录时间更新**

修改 `backend/app/api/auth.py` 的 login 函数（第58-80行）：

```python
@router.post("/login")
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    # 获取客户端 IP
    client_ip = request.client.host if request.client else "unknown"

    # 检查登录速率限制
    if not await check_login_rate_limit(client_ip):
        raise HTTPException(
            status_code=429,
            detail=f"登录尝试次数过多，请 {LOGIN_WINDOW_MINUTES} 分钟后再试"
        )

    result = await db.execute(select(User).where(User.username == body.username))
    user = result.scalar_one_or_none()
    if user is None or not user.hashed_password:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 检查用户是否已停用
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被停用，请联系管理员")
    
    # 更新最后登录时间
    from datetime import datetime, timezone
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()
    
    token = create_access_token({"sub": str(user.id)})
    return {
        "token": token,
        "user": UserOut.model_validate(user).model_dump(),
    }
```

- [ ] **Step 2: 提交登录修改**

```bash
git add backend/app/api/auth.py
git commit -m "feat(auth): 用户名密码登录检查停用状态并记录登录时间"
```

### Task 5: 添加用户停用/激活 API 端点

**Files:**
- Modify: `backend/app/api/users.py`

- [ ] **Step 1: 添加 toggle_active 端点**

修改 `backend/app/api/users.py`，在文件末尾添加：

```python
from app.schemas.user import UserOut, UserAdminUpdate, UserCreate, UserActiveUpdate

# ... 现有代码 ...

@router.put("/{user_id}/active", response_model=UserOut)
async def toggle_active(
    user_id: int,
    body: UserActiveUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """停用/激活用户"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能修改自己的状态")
    if user.is_admin:
        raise HTTPException(status_code=400, detail="不能停用管理员账号")
    
    user.is_active = body.is_active
    await db.commit()
    await db.refresh(user)
    return user
```

注意：需要在文件顶部的 import 中添加 `UserActiveUpdate`。

- [ ] **Step 2: 提交 API 修改**

```bash
git add backend/app/api/users.py
git commit -m "feat(users): 添加用户停用/激活 API 端点"
```

### Task 6: 添加自动停用定时任务

**Files:**
- Modify: `backend/app/main.py`

- [ ] **Step 1: 修改 periodic_cleanup 函数**

修改 `backend/app/main.py` 的 `periodic_cleanup` 函数（第20-32行）：

```python
async def periodic_cleanup():
    """定时清理任务：每小时执行一次"""
    while True:
        await asyncio.sleep(3600)  # 1小时
        try:
            from app.services.download_service import cleanup_expired_tokens
            from app.services.task_manager import task_manager
            from app.models.user import User
            from datetime import datetime, timezone, timedelta
            from sqlalchemy import update

            cleanup_expired_tokens()
            task_manager.cleanup_old_tasks(max_age_hours=24)
            
            # 自动停用超过30天未登录的非管理员用户
            async with async_session() as session:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
                result = await session.execute(
                    update(User)
                    .where(User.is_admin == False)
                    .where(User.is_active == True)
                    .where((User.last_login_at == None) | (User.last_login_at < cutoff_date))
                    .values(is_active=False)
                    .returning(User.id)
                )
                deactivated_count = len(result.fetchall())
                await session.commit()
                if deactivated_count > 0:
                    logger.info(f"已自动停用 {deactivated_count} 个长期未登录用户")
            
            logger.info("已完成定时清理：过期 token、旧任务和停用长期未登录用户")
        except Exception as e:
            logger.error(f"清理任务失败: {e}")
```

- [ ] **Step 2: 提交定时任务修改**

```bash
git add backend/app/main.py
git commit -m "feat(cron): 添加自动停用30天未登录用户的定时任务"
```

### Task 7: 修改前端用户管理页面

**Files:**
- Modify: `frontend/src/views/admin/UserManage.vue`
- Modify: `frontend/src/api/index.js`

- [ ] **Step 1: 添加前端 API 方法**

修改 `frontend/src/api/index.js`，在 usersAPI 中添加 toggleActive 方法：

```javascript
export const usersAPI = {
  getList: () => api.get('/users'),
  create: (data) => api.post('/users', data),
  toggleAdmin: (id, isAdmin) => api.put(`/users/${id}/admin`, { is_admin: isAdmin }),
  toggleActive: (id, isActive) => api.put(`/users/${id}/active`, { is_active: isActive }),
}
```

- [ ] **Step 2: 修改用户管理页面模板**

修改 `frontend/src/views/admin/UserManage.vue`，完整替换为：

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>用户管理</h2>
        <el-button type="primary" size="small" @click="showDialog = true">新增用户</el-button>
      </div>
      <el-table :data="list" stripe>
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_admin ? 'danger' : 'info'">{{ row.is_admin ? '管理员' : '普通用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'">{{ row.is_active ? '正常' : '已停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最后登录" width="140">
          <template #default="{ row }">
            {{ row.last_login_at ? new Date(row.last_login_at).toLocaleString() : '从未登录' }}
          </template>
        </el-table-column>
        <el-table-column label="注册时间" width="140">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_admin"
              :type="row.is_active ? 'warning' : 'success'"
              size="small"
              @click="toggleActive(row)"
            >
              {{ row.is_active ? '停用' : '激活' }}
            </el-button>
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

      <el-dialog v-model="showDialog" title="新增用户" width="400px">
        <el-form :model="form" label-width="80px">
          <el-form-item label="用户名" required>
            <el-input v-model="form.username" placeholder="请输入用户名" />
          </el-form-item>
          <el-form-item label="密码" required>
            <el-input v-model="form.password" type="password" placeholder="请输入密码" show-password />
          </el-form-item>
          <el-form-item label="邮箱">
            <el-input v-model="form.email" placeholder="请输入邮箱（可选）" />
          </el-form-item>
          <el-form-item label="角色">
            <el-checkbox v-model="form.is_admin">设为管理员</el-checkbox>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button size="small" @click="showDialog = false">取消</el-button>
          <el-button type="primary" size="small" @click="createUser" :loading="submitting">确定</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { usersAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const list = ref([])
const showDialog = ref(false)
const submitting = ref(false)
const form = ref({ username: '', password: '', email: '', is_admin: false })

onMounted(async () => {
  const { data } = await usersAPI.getList()
  list.value = data
})

async function toggleActive(row) {
  try {
    await usersAPI.toggleActive(row.id, !row.is_active)
    ElMessage.success(row.is_active ? '已停用' : '已激活')
    row.is_active = !row.is_active
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  }
}

async function toggleAdmin(row) {
  try {
    await usersAPI.toggleAdmin(row.id, !row.is_admin)
    ElMessage.success('已更新')
    row.is_admin = !row.is_admin
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

async function createUser() {
  if (!form.value.username || !form.value.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  submitting.value = true
  try {
    const { data } = await usersAPI.create(form.value)
    list.value.unshift(data)
    showDialog.value = false
    form.value = { username: '', password: '', email: '', is_admin: false }
    ElMessage.success('创建成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '创建失败')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
</style>
```

- [ ] **Step 3: 提交前端修改**

```bash
git add frontend/src/views/admin/UserManage.vue frontend/src/api/index.js
git commit -m "feat(users): 前端用户管理添加停用/激活功能"
```

### Task 8: 数据库迁移

**Files:**
- N/A（手动执行 SQL）

- [ ] **Step 1: 在数据库执行迁移 SQL**

连接到 PostgreSQL 数据库，执行以下 SQL：

```sql
-- 1. 为 users 表添加字段
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP WITH TIME ZONE;

-- 2. 更新现有用户数据
UPDATE users SET is_active = TRUE WHERE is_active IS NULL;
UPDATE users SET last_login_at = created_at WHERE last_login_at IS NULL;
```

- [ ] **Step 2: 验证数据库结构**

```sql
SELECT column_name, data_type, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'users' AND column_name IN ('is_active', 'last_login_at');
```

预期输出应显示两个字段已添加。

---

## Phase 3: 需求 3 - 软件合规查询功能

### Task 9: 创建软件合规数据模型

**Files:**
- Create: `backend/app/models/software_compliance.py`
- Modify: `backend/app/models/__init__.py`

- [ ] **Step 1: 创建软件合规模型**

创建 `backend/app/models/software_compliance.py`：

```python
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class SoftwareCompliance(Base):
    """软件合规清单表"""
    __tablename__ = "software_compliance"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200))  # 软件名称
    version: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 版本
    publisher: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 发行者
    is_open_source: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否开源
    country: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 厂商国籍
    usage: Mapped[str | None] = mapped_column(Text, nullable=True)  # 软件用途
    usage_type: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件使用性质
    category: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 软件分类
    alternatives: Mapped[str | None] = mapped_column(Text, nullable=True)  # 可替代软件
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)  # 备注
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )


class SoftwareComplianceApplication(Base):
    """软件合规申请表"""
    __tablename__ = "software_compliance_applications"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    software_name: Mapped[str] = mapped_column(String(200))
    version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    usage: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)  # 申请原因
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, approved, rejected
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
```

- [ ] **Step 2: 更新模型导出**

修改 `backend/app/models/__init__.py`，添加新模型的导出：

```python
from app.models.user import User
from app.models.software import Software
from app.models.shared_tool import SharedTool
from app.models.download_log import DownloadLog
from app.models.category import Category
from app.models.ocr_usage import OCRUsage
from app.models.software_compliance import SoftwareCompliance, SoftwareComplianceApplication

__all__ = [
    "User",
    "Software",
    "SharedTool",
    "DownloadLog",
    "Category",
    "OCRUsage",
    "SoftwareCompliance",
    "SoftwareComplianceApplication",
]
```

- [ ] **Step 3: 提交模型创建**

```bash
git add backend/app/models/software_compliance.py backend/app/models/__init__.py
git commit -m "feat(models): 添加软件合规清单和申请模型"
```

### Task 10: 创建软件合规 Schema

**Files:**
- Create: `backend/app/schemas/software_compliance.py`

- [ ] **Step 1: 创建 Schema 文件**

创建 `backend/app/schemas/software_compliance.py`：

```python
from pydantic import BaseModel
from datetime import datetime


# ===== 软件合规清单 =====
class SoftwareComplianceOut(BaseModel):
    id: int
    name: str
    version: str | None
    publisher: str | None
    is_open_source: bool
    country: str | None
    usage: str | None
    usage_type: str | None
    category: str | None
    alternatives: str | None
    remarks: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SoftwareComplianceCreate(BaseModel):
    name: str
    version: str | None = None
    publisher: str | None = None
    is_open_source: bool = False
    country: str | None = None
    usage: str | None = None
    usage_type: str | None = None
    category: str | None = None
    alternatives: str | None = None
    remarks: str | None = None


class SoftwareComplianceUpdate(BaseModel):
    name: str | None = None
    version: str | None = None
    publisher: str | None = None
    is_open_source: bool | None = None
    country: str | None = None
    usage: str | None = None
    usage_type: str | None = None
    category: str | None = None
    alternatives: str | None = None
    remarks: str | None = None


# ===== 软件合规申请 =====
class ApplicationCreate(BaseModel):
    software_name: str
    version: str | None = None
    usage: str | None = None
    reason: str | None = None


class ApplicationOut(BaseModel):
    id: int
    user_id: int
    software_name: str
    version: str | None
    usage: str | None
    reason: str | None
    status: str
    review_comment: str | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationReview(BaseModel):
    status: str  # approved / rejected
    review_comment: str | None = None
```

- [ ] **Step 2: 提交 Schema 创建**

```bash
git add backend/app/schemas/software_compliance.py
git commit -m "feat(schemas): 添加软件合规 Schema 定义"
```

### Task 11: 创建软件合规 API 端点

**Files:**
- Create: `backend/app/api/software_compliance.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: 创建 API 文件**

创建 `backend/app/api/software_compliance.py`：

```python
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.models.software_compliance import SoftwareCompliance, SoftwareComplianceApplication
from app.schemas.software_compliance import (
    SoftwareComplianceOut, SoftwareComplianceCreate, SoftwareComplianceUpdate,
    ApplicationCreate, ApplicationOut, ApplicationReview
)
from app.utils.dependencies import get_current_user, get_admin_user
from datetime import datetime, timezone

router = APIRouter(prefix="/api/software-compliance", tags=["software-compliance"])


# ===== 软件合规清单 API =====

@router.get("/list", response_model=list[SoftwareComplianceOut])
async def list_software_compliance(
    keyword: str | None = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """查询软件合规清单（支持模糊搜索）"""
    stmt = select(SoftwareCompliance).order_by(SoftwareCompliance.id)
    if keyword:
        pattern = f"%{keyword}%"
        stmt = stmt.where(
            or_(
                SoftwareCompliance.name.ilike(pattern),
                SoftwareCompliance.publisher.ilike(pattern),
                SoftwareCompliance.category.ilike(pattern),
            )
        )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=SoftwareComplianceOut)
async def create_software_compliance(
    body: SoftwareComplianceCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """新增软件合规记录（管理员）"""
    item = SoftwareCompliance(**body.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.put("/{item_id}", response_model=SoftwareComplianceOut)
async def update_software_compliance(
    item_id: int,
    body: SoftwareComplianceUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """更新软件合规记录（管理员）"""
    result = await db.execute(select(SoftwareCompliance).where(SoftwareCompliance.id == item_id))
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/{item_id}")
async def delete_software_compliance(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """删除软件合规记录（管理员）"""
    result = await db.execute(select(SoftwareCompliance).where(SoftwareCompliance.id == item_id))
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="记录不存在")
    await db.delete(item)
    await db.commit()
    return {"message": "已删除"}


# ===== 软件合规申请 API =====

@router.post("/applications", response_model=ApplicationOut)
async def submit_application(
    body: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """提交软件合规申请"""
    application = SoftwareComplianceApplication(
        user_id=current_user.id,
        **body.model_dump()
    )
    db.add(application)
    await db.commit()
    await db.refresh(application)
    return application


@router.get("/applications/my", response_model=list[ApplicationOut])
async def get_my_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查看自己提交的申请"""
    result = await db.execute(
        select(SoftwareComplianceApplication)
        .where(SoftwareComplianceApplication.user_id == current_user.id)
        .order_by(SoftwareComplianceApplication.created_at.desc())
    )
    return result.scalars().all()


@router.get("/applications/pending", response_model=list[ApplicationOut])
async def get_pending_applications(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """查看待审核申请（管理员）"""
    result = await db.execute(
        select(SoftwareComplianceApplication)
        .where(SoftwareComplianceApplication.status == "pending")
        .order_by(SoftwareComplianceApplication.created_at.desc())
    )
    return result.scalars().all()


@router.put("/applications/{app_id}/review", response_model=ApplicationOut)
async def review_application(
    app_id: int,
    body: ApplicationReview,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_admin_user),
):
    """审核申请（管理员）"""
    result = await db.execute(
        select(SoftwareComplianceApplication).where(SoftwareComplianceApplication.id == app_id)
    )
    app = result.scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=404, detail="申请不存在")
    if app.status != "pending":
        raise HTTPException(status_code=400, detail="该申请已审核")
    
    app.status = body.status
    app.review_comment = body.review_comment
    app.reviewer_id = current_user.id
    app.reviewed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(app)
    return app
```

- [ ] **Step 2: 在 main.py 注册路由**

修改 `backend/app/main.py`，在 import 部分添加：

```python
from app.api import auth, tools, software, shared_tools, categories, users, software_compliance
```

在路由注册部分添加：

```python
app.include_router(software_compliance.router)
```

- [ ] **Step 3: 提交 API 创建**

```bash
git add backend/app/api/software_compliance.py backend/app/main.py
git commit -m "feat(api): 添加软件合规查询和申请 API 端点"
```

### Task 12: 创建前端软件合规页面

**Files:**
- Create: `frontend/src/views/SoftwareCompliance.vue`
- Modify: `frontend/src/router/index.js`
- Modify: `frontend/src/components/AppLayout.vue`
- Modify: `frontend/src/api/index.js`

- [ ] **Step 1: 添加前端 API 方法**

修改 `frontend/src/api/index.js`，在文件末尾添加：

```javascript
export const softwareComplianceAPI = {
  // 合规清单
  getList: (keyword) => api.get('/software-compliance/list', { params: { keyword } }),
  create: (data) => api.post('/software-compliance', data),
  update: (id, data) => api.put(`/software-compliance/${id}`, data),
  delete: (id) => api.delete(`/software-compliance/${id}`),
  
  // 申请
  submitApplication: (data) => api.post('/software-compliance/applications', data),
  getMyApplications: () => api.get('/software-compliance/applications/my'),
  getPendingApplications: () => api.get('/software-compliance/applications/pending'),
  reviewApplication: (id, data) => api.put(`/software-compliance/applications/${id}/review`, data),
}
```

- [ ] **Step 2: 创建用户页面**

创建 `frontend/src/views/SoftwareCompliance.vue`：

```vue
<template>
  <AppLayout>
    <div class="compliance-page">
      <div class="page-header">
        <h2>软件合规查询</h2>
        <div class="header-actions">
          <el-button type="primary" size="small" @click="showApplyDialog = true">提交申请</el-button>
          <el-button size="small" @click="loadMyApplications">我的申请</el-button>
        </div>
      </div>

      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 16px"
      >
        此清单为初步评估，如发现错误，可反馈至综合管理中心赵益义进行修正
      </el-alert>

      <el-input
        v-model="keyword"
        placeholder="搜索软件名称、发行者或分类..."
        clearable
        @input="handleSearch"
        style="margin-bottom: 16px; max-width: 400px"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>

      <el-table :data="list" stripe v-loading="loading">
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="name" label="软件名称" min-width="150" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="publisher" label="发行者" min-width="120" />
        <el-table-column label="是否开源" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_open_source ? 'success' : 'warning'" size="small">
              {{ row.is_open_source ? '开源' : '商业' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="country" label="厂商国籍" width="90" />
        <el-table-column prop="usage" label="软件用途" min-width="150" show-overflow-tooltip />
        <el-table-column prop="usage_type" label="使用性质" width="90" />
        <el-table-column prop="category" label="软件分类" width="90" />
        <el-table-column prop="alternatives" label="可替代软件" min-width="150" show-overflow-tooltip />
        <el-table-column prop="remarks" label="备注" min-width="120" show-overflow-tooltip />
      </el-table>

      <!-- 申请弹窗 -->
      <el-dialog v-model="showApplyDialog" title="软件合规申请" width="500px">
        <el-form :model="applyForm" label-width="100px">
          <el-form-item label="软件名称" required>
            <el-input v-model="applyForm.software_name" placeholder="请输入软件名称" />
          </el-form-item>
          <el-form-item label="版本">
            <el-input v-model="applyForm.version" placeholder="请输入版本号（可选）" />
          </el-form-item>
          <el-form-item label="软件用途">
            <el-input v-model="applyForm.usage" type="textarea" :rows="2" placeholder="请输入软件用途" />
          </el-form-item>
          <el-form-item label="申请原因">
            <el-input v-model="applyForm.reason" type="textarea" :rows="2" placeholder="请输入申请原因" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showApplyDialog = false">取消</el-button>
          <el-button type="primary" @click="submitApplication" :loading="submitting">提交</el-button>
        </template>
      </el-dialog>

      <!-- 我的申请弹窗 -->
      <el-dialog v-model="showMyApplications" title="我的申请" width="700px">
        <el-table :data="myApplications" v-loading="loadingMy">
          <el-table-column prop="software_name" label="软件名称" width="150" />
          <el-table-column prop="version" label="版本" width="100" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="statusMap[row.status]" size="small">{{ statusText[row.status] }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="review_comment" label="审核意见" min-width="150" show-overflow-tooltip />
          <el-table-column label="提交时间" width="160">
            <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
          </el-table-column>
        </el-table>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { softwareComplianceAPI } from '../api'
import AppLayout from '../components/AppLayout.vue'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'

const list = ref([])
const loading = ref(false)
const keyword = ref('')
const showApplyDialog = ref(false)
const showMyApplications = ref(false)
const submitting = ref(false)
const loadingMy = ref(false)
const myApplications = ref([])
const applyForm = ref({
  software_name: '',
  version: '',
  usage: '',
  reason: ''
})

const statusMap = {
  pending: 'warning',
  approved: 'success',
  rejected: 'danger'
}
const statusText = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已拒绝'
}

onMounted(() => {
  fetchList()
})

async function fetchList() {
  loading.value = true
  try {
    const { data } = await softwareComplianceAPI.getList(keyword.value || undefined)
    list.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    fetchList()
  }, 300)
}

async function submitApplication() {
  if (!applyForm.value.software_name) {
    ElMessage.warning('请输入软件名称')
    return
  }
  submitting.value = true
  try {
    await softwareComplianceAPI.submitApplication(applyForm.value)
    ElMessage.success('申请已提交')
    showApplyDialog.value = false
    applyForm.value = { software_name: '', version: '', usage: '', reason: '' }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '提交失败')
  } finally {
    submitting.value = false
  }
}

async function loadMyApplications() {
  loadingMy.value = true
  showMyApplications.value = true
  try {
    const { data } = await softwareComplianceAPI.getMyApplications()
    myApplications.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loadingMy.value = false
  }
}
</script>

<style scoped>
.compliance-page { max-width: 1400px; margin: 0 auto; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.header-actions { display: flex; gap: 8px; }
</style>
```

- [ ] **Step 3: 添加路由**

修改 `frontend/src/router/index.js`，在 routes 数组中添加（在 shared-tools 路由之后）：

```javascript
{
  path: '/software-compliance',
  component: () => import('../views/SoftwareCompliance.vue'),
  meta: { requiresAuth: true },
},
```

- [ ] **Step 4: 添加菜单项**

修改 `frontend/src/components/AppLayout.vue`，在 `<el-menu-item index="/shared-tools">` 之后添加：

```vue
<el-menu-item index="/software-compliance">软件合规</el-menu-item>
```

- [ ] **Step 5: 提交前端用户页面**

```bash
git add frontend/src/views/SoftwareCompliance.vue frontend/src/router/index.js frontend/src/components/AppLayout.vue frontend/src/api/index.js
git commit -m "feat(frontend): 添加软件合规查询用户页面"
```

### Task 13: 创建软件合规管理页面

**Files:**
- Create: `frontend/src/views/admin/SoftwareComplianceManage.vue`
- Modify: `frontend/src/router/index.js`
- Modify: `frontend/src/components/AppLayout.vue`

- [ ] **Step 1: 创建管理页面**

创建 `frontend/src/views/admin/SoftwareComplianceManage.vue`：

```vue
<template>
  <AppLayout>
    <div class="admin-page">
      <div class="page-header">
        <h2>软件合规管理</h2>
        <el-button type="primary" size="small" @click="openAddDialog">新增记录</el-button>
      </div>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="合规清单" name="list">
          <el-input
            v-model="keyword"
            placeholder="搜索..."
            clearable
            @input="handleSearch"
            style="margin-bottom: 16px; max-width: 300px"
          />
          <el-table :data="list" stripe v-loading="loading">
            <el-table-column prop="name" label="软件名称" min-width="120" />
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="publisher" label="发行者" min-width="100" />
            <el-table-column label="是否开源" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_open_source ? 'success' : 'warning'" size="small">
                  {{ row.is_open_source ? '开源' : '商业' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="country" label="国籍" width="70" />
            <el-table-column prop="category" label="分类" width="80" />
            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="openEditDialog(row)">编辑</el-button>
                <el-popconfirm title="确定删除？" @confirm="deleteItem(row.id)">
                  <template #reference>
                    <el-button type="danger" link size="small">删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="待审核申请" name="pending">
          <el-table :data="pendingApplications" stripe v-loading="loadingPending">
            <el-table-column prop="software_name" label="软件名称" width="150" />
            <el-table-column prop="version" label="版本" width="80" />
            <el-table-column prop="usage" label="用途" min-width="150" show-overflow-tooltip />
            <el-table-column prop="reason" label="原因" min-width="150" show-overflow-tooltip />
            <el-table-column label="提交时间" width="160">
              <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
            </el-table-column>
            <el-table-column label="操作" width="180" fixed="right">
              <template #default="{ row }">
                <el-button type="success" size="small" @click="reviewApplication(row, 'approved')">通过</el-button>
                <el-button type="danger" size="small" @click="openRejectDialog(row)">拒绝</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>

      <!-- 新增/编辑弹窗 -->
      <el-dialog v-model="showDialog" :title="editMode ? '编辑记录' : '新增记录'" width="600px">
        <el-form :model="form" label-width="100px">
          <el-form-item label="软件名称" required>
            <el-input v-model="form.name" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="版本">
                <el-input v-model="form.version" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="发行者">
                <el-input v-model="form.publisher" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row>
            <el-col :span="12">
              <el-form-item label="是否开源">
                <el-switch v-model="form.is_open_source" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="厂商国籍">
                <el-input v-model="form.country" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="软件用途">
            <el-input v-model="form.usage" type="textarea" :rows="2" />
          </el-form-item>
          <el-row>
            <el-col :span="12">
              <el-form-item label="使用性质">
                <el-input v-model="form.usage_type" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="软件分类">
                <el-input v-model="form.category" />
              </el-form-item>
            </el-col>
          </el-row>
          <el-form-item label="可替代软件">
            <el-input v-model="form.alternatives" type="textarea" :rows="2" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="form.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showDialog = false">取消</el-button>
          <el-button type="primary" @click="saveItem" :loading="saving">保存</el-button>
        </template>
      </el-dialog>

      <!-- 拒绝原因弹窗 -->
      <el-dialog v-model="showRejectDialog" title="拒绝原因" width="400px">
        <el-input v-model="rejectReason" type="textarea" :rows="3" placeholder="请输入拒绝原因" />
        <template #footer>
          <el-button @click="showRejectDialog = false">取消</el-button>
          <el-button type="danger" @click="confirmReject" :loading="rejecting">确认拒绝</el-button>
        </template>
      </el-dialog>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { softwareComplianceAPI } from '../../api'
import AppLayout from '../../components/AppLayout.vue'
import { ElMessage } from 'element-plus'

const activeTab = ref('list')
const list = ref([])
const loading = ref(false)
const keyword = ref('')
const showDialog = ref(false)
const editMode = ref(false)
const editId = ref(null)
const saving = ref(false)
const form = ref({
  name: '', version: '', publisher: '', is_open_source: false,
  country: '', usage: '', usage_type: '', category: '',
  alternatives: '', remarks: ''
})

const pendingApplications = ref([])
const loadingPending = ref(false)
const showRejectDialog = ref(false)
const rejectReason = ref('')
const rejecting = ref(false)
const currentRejectApp = ref(null)

onMounted(() => {
  fetchList()
})

watch(activeTab, (val) => {
  if (val === 'pending') {
    fetchPendingApplications()
  }
})

async function fetchList() {
  loading.value = true
  try {
    const { data } = await softwareComplianceAPI.getList(keyword.value || undefined)
    list.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

let searchTimer = null
function handleSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => fetchList(), 300)
}

function openAddDialog() {
  editMode.value = false
  editId.value = null
  form.value = {
    name: '', version: '', publisher: '', is_open_source: false,
    country: '', usage: '', usage_type: '', category: '',
    alternatives: '', remarks: ''
  }
  showDialog.value = true
}

function openEditDialog(row) {
  editMode.value = true
  editId.value = row.id
  form.value = { ...row }
  showDialog.value = true
}

async function saveItem() {
  if (!form.value.name) {
    ElMessage.warning('请输入软件名称')
    return
  }
  saving.value = true
  try {
    if (editMode.value) {
      await softwareComplianceAPI.update(editId.value, form.value)
      ElMessage.success('已更新')
    } else {
      await softwareComplianceAPI.create(form.value)
      ElMessage.success('已添加')
    }
    showDialog.value = false
    fetchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function deleteItem(id) {
  try {
    await softwareComplianceAPI.delete(id)
    ElMessage.success('已删除')
    fetchList()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

async function fetchPendingApplications() {
  loadingPending.value = true
  try {
    const { data } = await softwareComplianceAPI.getPendingApplications()
    pendingApplications.value = data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loadingPending.value = false
  }
}

async function reviewApplication(row, status) {
  try {
    await softwareComplianceAPI.reviewApplication(row.id, { status })
    ElMessage.success('已审核')
    fetchPendingApplications()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '审核失败')
  }
}

function openRejectDialog(row) {
  currentRejectApp.value = row
  rejectReason.value = ''
  showRejectDialog.value = true
}

async function confirmReject() {
  if (!currentRejectApp.value) return
  rejecting.value = true
  try {
    await softwareComplianceAPI.reviewApplication(currentRejectApp.value.id, {
      status: 'rejected',
      review_comment: rejectReason.value
    })
    ElMessage.success('已拒绝')
    showRejectDialog.value = false
    fetchPendingApplications()
  } catch (e) {
    ElMessage.error('操作失败')
  } finally {
    rejecting.value = false
  }
}
</script>

<style scoped>
.admin-page h2 { margin-bottom: 16px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
</style>
```

- [ ] **Step 2: 添加管理路由**

修改 `frontend/src/router/index.js`，在 admin 路由组中添加：

```javascript
{
  path: '/admin/software-compliance',
  component: () => import('../views/admin/SoftwareComplianceManage.vue'),
  meta: { requiresAuth: true, requiresAdmin: true },
},
```

- [ ] **Step 3: 添加管理菜单项**

修改 `frontend/src/components/AppLayout.vue`，在管理后台子菜单中添加：

```vue
<el-menu-item index="/admin/software-compliance">合规管理</el-menu-item>
```

- [ ] **Step 4: 提交管理页面**

```bash
git add frontend/src/views/admin/SoftwareComplianceManage.vue frontend/src/router/index.js frontend/src/components/AppLayout.vue
git commit -m "feat(frontend): 添加软件合规管理页面"
```

### Task 14: 数据库迁移（软件合规表）

**Files:**
- N/A（手动执行 SQL）

- [ ] **Step 1: 执行数据库迁移 SQL**

```sql
-- 创建软件合规清单表
CREATE TABLE software_compliance (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    publisher VARCHAR(200),
    is_open_source BOOLEAN DEFAULT FALSE,
    country VARCHAR(50),
    usage TEXT,
    usage_type VARCHAR(50),
    category VARCHAR(50),
    alternatives TEXT,
    remarks TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 创建软件合规申请表
CREATE TABLE software_compliance_applications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    software_name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    usage TEXT,
    reason TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    reviewer_id INTEGER REFERENCES users(id),
    review_comment TEXT,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 创建索引
CREATE INDEX idx_software_compliance_name ON software_compliance(name);
CREATE INDEX idx_applications_user ON software_compliance_applications(user_id);
CREATE INDEX idx_applications_status ON software_compliance_applications(status);
```

- [ ] **Step 2: 验证表结构**

```sql
SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'software_compliance%';
```

---

## Phase 4: 验证与部署

### Task 15: 功能验证

- [ ] **Step 1: 验证用户停用功能**

1. 启动后端服务：
```bash
cd backend && source venv/bin/activate && uvicorn app.main:app --reload
```

2. 启动前端服务：
```bash
cd frontend && npm run dev
```

3. 测试步骤：
   - 管理员登录，进入用户管理
   - 停用一个用户
   - 该用户尝试登录，应显示"账号已被停用"
   - 该用户通过钉钉扫码登录，应自动激活并成功登录

- [ ] **Step 2: 验证软件合规功能**

1. 访问软件合规页面
2. 测试搜索功能
3. 测试提交申请
4. 管理员审核申请

- [ ] **Step 3: 最终提交**

```bash
git add -A
git status  # 确认所有修改
git push origin main
```

---

## 文件变更清单

### 新增文件
- `backend/app/models/software_compliance.py`
- `backend/app/schemas/software_compliance.py`
- `backend/app/api/software_compliance.py`
- `frontend/src/views/SoftwareCompliance.vue`
- `frontend/src/views/admin/SoftwareComplianceManage.vue`

### 修改文件
- `backend/app/models/user.py` - 添加 is_active, last_login_at 字段
- `backend/app/schemas/user.py` - 添加 UserActiveUpdate schema
- `backend/app/services/auth.py` - 钉钉登录自动激活
- `backend/app/api/auth.py` - 用户名密码登录检查状态
- `backend/app/api/users.py` - 添加 toggle_active 端点
- `backend/app/main.py` - 添加定时任务和路由注册
- `frontend/src/components/AppLayout.vue` - 菜单项修改
- `frontend/src/views/Home.vue` - 首页卡片改名
- `frontend/src/views/Software.vue` - 页面标题改名
- `frontend/src/views/admin/UserManage.vue` - 添加停用功能
- `frontend/src/router/index.js` - 添加新路由
- `frontend/src/api/index.js` - 添加新 API

---

## 数据库迁移汇总

```sql
-- Phase 2: 用户停用功能
ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMP WITH TIME ZONE;
UPDATE users SET is_active = TRUE WHERE is_active IS NULL;
UPDATE users SET last_login_at = created_at WHERE last_login_at IS NULL;

-- Phase 3: 软件合规功能
CREATE TABLE software_compliance (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    publisher VARCHAR(200),
    is_open_source BOOLEAN DEFAULT FALSE,
    country VARCHAR(50),
    usage TEXT,
    usage_type VARCHAR(50),
    category VARCHAR(50),
    alternatives TEXT,
    remarks TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE software_compliance_applications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    software_name VARCHAR(200) NOT NULL,
    version VARCHAR(100),
    usage TEXT,
    reason TEXT,
    status VARCHAR(20) DEFAULT 'pending',
    reviewer_id INTEGER REFERENCES users(id),
    review_comment TEXT,
    reviewed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_software_compliance_name ON software_compliance(name);
CREATE INDEX idx_applications_user ON software_compliance_applications(user_id);
CREATE INDEX idx_applications_status ON software_compliance_applications(status);
```
