# 第一阶段实施方案

> 审批后按方案逐项实施，每项完成后提交部署测试

---

## 方案一：错误信息友好化

### 问题现状

后端 **14 处**代码将 Python 异常的 `str(e)` 直接暴露给前端用户，包括：
- API 层 5 处 `HTTPException(detail=str(e))`
- API 层 2 处导入错误行详情
- API 层 1 处任务 error 字段
- Processor 层 6 处 `RuntimeError(str(e))`

全局异常处理器（`main.py:161-167`）已存在且处理正确，但上述代码在到达全局处理器之前就自行构造了含 `str(e)` 的响应。

### 修改策略

**核心原则**：日志记录完整异常（`exc_info=True`），用户只看到通用友好提示，特殊业务错误保留可理解的描述。

#### 1. Processor 层（7 处）— RuntimeError 中的 `str(e)` 替换

| 文件 | 行号 | 当前代码 | 替换为 |
|------|------|---------|--------|
| `processors/excel_convert.py` | 128 | `raise RuntimeError(f"转换失败: {str(e)}")` | `raise RuntimeError("Excel 格式转换失败，请检查文件是否损坏")` |
| `processors/excel_merge.py` | 90 | `raise RuntimeError(f"合并失败: {str(e)}")` | `raise RuntimeError("Excel 合并失败，请检查文件格式是否一致")` |
| `processors/excel_split.py` | 101 | `raise RuntimeError(f"拆分失败: {str(e)}")` | `raise RuntimeError("Excel 拆分失败，请检查文件和数据格式")` |
| `processors/pdf_compress.py` | 105 | `raise RuntimeError(f"压缩失败: {str(e)}")` | `raise RuntimeError("PDF 压缩失败，请检查文件是否正常")` |
| `processors/pdf_merge.py` | 82 | `raise RuntimeError(f"合并失败: {str(e)}")` | `raise RuntimeError("PDF 合并失败，请检查文件是否正常")` |
| `processors/pdf_split.py` | 96 | `raise RuntimeError(f"拆分失败: {str(e)}")` | `raise RuntimeError("PDF 拆分失败，请检查文件和页码范围")` |
| `processors/word_to_pdf.py` | 91-93 | `error_msg = e.stderr.decode() ... raise RuntimeError(f"转换失败: {error_msg}")` | `raise RuntimeError("Word 转 PDF 转换失败，请检查文件是否损坏")` |

> ⚠️ `word_to_pdf.py` 的特殊风险：`e.stderr.decode()` 会暴露 LibreOffice 子进程 stderr，可能包含服务器路径、配置等内部信息，比单纯 `str(e)` 更危险，必须修复。
>
> 这些 Processor 的 `logger.error(..., exc_info=True)` 已存在，日志中保留完整异常栈，不影响调试。`word_to_pdf.py` 修改时需保留对 `e.stderr` 的日志记录。

#### 2. API 层 — HTTPException（5 处）

| 文件 | 行号 | 当前代码 | 替换为 |
|------|------|---------|--------|
| `api/tools.py` | 718 | `HTTPException(400, f"无法读取文件: {str(e)}")` | `HTTPException(400, "无法读取文件，请检查文件格式是否正确")` |
| `api/software.py` | 130 | `HTTPException(400, f"平台配置无效: {str(e)}")` | `HTTPException(400, "平台配置无效，请检查提交的数据")` |
| `api/software.py` | 220 | `HTTPException(400, f"平台配置无效: {str(e)}")` | `HTTPException(400, "平台配置无效，请检查提交的数据")` |
| `api/bank_codes.py` | 393 | `HTTPException(500, f"导入失败: {str(e)}")` | `HTTPException(500, "联行号数据导入失败，请检查文件格式")` |
| `api/software_compliance.py` | 207 | `HTTPException(500, f"导入失败: {str(e)}")` | `HTTPException(500, "合规数据导入失败，请检查文件格式")` |

> 导入失败的 500 错误需要在 `except` 块中加 `logger.error(..., exc_info=True)` 以保留异常栈。

#### 3. API 层 — 导入错误行详情（2 处）

| 文件 | 行号 | 处理方式 |
|------|------|---------|
| `api/bank_codes.py` | 362 | `errors.append(f"第{row_num}行: {str(e)}")` → `errors.append(f"第{row_num}行数据异常")` |
| `api/software_compliance.py` | 175 | `errors.append(f"第{row_num}行: {str(e)}")` → `errors.append(f"第{row_num}行数据异常")` |

> 行号信息保留（对用户定位问题有用），但去掉 `str(e)` 的异常细节。

#### 4. API 层 — 任务 error 字段（1 处）

| 文件 | 行号 | 当前代码 | 替换为 |
|------|------|---------|--------|
| `api/tools.py` | 201 | `task_manager.complete_task(task_id, False, str(e))` | `task_manager.complete_task(task_id, False, "文件处理失败，请检查文件是否正常")` |

> 任务 error 通过 SSE 流推送给前端，必须友好化。`logger.error` 已在 200 行记录完整异常。

#### 5. Service 层 — OCR 错误（2 处，可选）

| 文件 | 行号 | 说明 |
|------|------|------|
| `services/cloud_ocr.py` | 165 | `OCRResult("", False, str(e))` — OCR 错误不直接展示给用户，经 pdf_to_word processor 处理后才到前端 |
| `services/cloud_ocr.py` | 281 | 同上 |

> 这两处的 `str(e)` 在 OCR 降级链路内部使用，不直接暴露给用户，可以暂不改。如需改，替换为通用错误信息即可。

### 涉及文件清单

```
backend/app/processors/excel_convert.py   — 1处
backend/app/processors/excel_merge.py     — 1处
backend/app/processors/excel_split.py     — 1处
backend/app/processors/pdf_compress.py    — 1处
backend/app/processors/pdf_merge.py       — 1处
backend/app/processors/pdf_split.py       — 1处
backend/app/processors/word_to_pdf.py     — 1处（含 LibreOffice stderr 泄露风险）
backend/app/api/tools.py                  — 2处
backend/app/api/software.py               — 2处
backend/app/api/bank_codes.py             — 2处（含加 logger.error）
backend/app/api/software_compliance.py    — 2处（含加 logger.error）
```

### 预估工时

**2-3 小时**（含验证）

---

## 方案二：并发任务限制改配置

### 问题现状

`task_manager.py:16` 硬编码 `MAX_CONCURRENT_TASKS = 2`，服务器升级后需改代码重新部署。

### 修改步骤

#### Step 1：在 `config.py` 添加配置项

```python
# 在 Settings 类的"用户管理"分组后面添加：

# 文件转换配置
max_concurrent_tasks: int = 2  # 最大并发转换任务数（2G内存推荐2，4G推荐3-4）
```

#### Step 2：修改 `task_manager.py`

```python
# 删除第16行的硬编码常量：
# MAX_CONCURRENT_TASKS = 2

# 在文件顶部添加导入：
from app.config import get_settings

# 修改 task_manager 实例化方式（文件底部）：
# 旧代码：
# task_manager = TaskManager()
# 新代码：
task_manager = TaskManager(max_concurrent=get_settings().max_concurrent_tasks)
```

> `TaskManager.__init__` 已有 `max_concurrent` 参数（第75行），无需修改类定义。

#### Step 3：在 `.env` 中添加（服务器端）

```bash
# 文件转换
MAX_CONCURRENT_TASKS=2  # 2G内存:2, 4G内存:3-4, 8G内存:5-8
```

### 涉及文件清单

```
backend/app/config.py            — 添加1个字段
backend/app/services/task_manager.py — 删除1行常量，改1行导入，改1行实例化
服务器 .env                       — 添加1行（手动操作）
```

### 预估工时

**0.5 小时**

---

## 方案三：数据库索引优化

### 问题现状

`download_logs` 表除主键外无任何索引，数据量随下载操作持续增长。当前虽无 SELECT 查询，但未来查询（下载历史、统计）会全表扫描。

### 索引方案

| 索引名 | 字段 | 类型 | 理由 |
|--------|------|------|------|
| `ix_download_logs_user_id` | `user_id` | 普通索引 | 按用户查下载历史 |
| `ix_download_logs_resource` | `resource_type, resource_id` | 联合索引 | 按资源统计下载次数 |
| `ix_download_logs_downloaded_at` | `downloaded_at` | 普通索引 | 按时间范围查询/清理 |

### 修改步骤

#### Step 1：在模型中声明索引

修改 `backend/app/models/download_log.py`：

```python
from sqlalchemy import String, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class DownloadLog(Base):
    __tablename__ = "download_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    resource_type: Mapped[str] = mapped_column(String(20))
    resource_id: Mapped[int] = mapped_column(Integer)
    downloaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    __table_args__ = (
        Index('ix_download_logs_resource', 'resource_type', 'resource_id'),
    )
```

#### Step 2：在服务器上执行 Alembic 迁移

```bash
cd /home/YOUR_USER/BizToolbox/backend
source venv/bin/activate
alembic revision --autogenerate -m "add download_logs indexes"
# 检查生成的迁移文件是否正确（应包含3个 CREATE INDEX）
alembic upgrade head
```

#### Step 3：部署

```bash
bash deploy/update.sh
```

### 涉及文件清单

```
backend/app/models/download_log.py    — 修改模型添加索引定义
backend/alembic/versions/xxx.py       — 自动生成的迁移文件（服务器上操作）
```

### 预估工时

**1 小时**（含服务器迁移执行和验证）

---

## 方案四：操作审计日志（轻量版）

### 问题现状

22 个管理员端点无任何操作记录，管理员增删改操作完全无法追溯。

### 设计方案

#### 模型设计

```python
# backend/app/models/audit_log.py

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    username: Mapped[str] = mapped_column(String(100))       # 冗余存储，防用户删除后丢失
    action: Mapped[str] = mapped_column(String(20))          # create/update/delete/approve/reject/import/clear
    resource_type: Mapped[str] = mapped_column(String(30))   # user/software/shared_tool/category/compliance/bank_code
    resource_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 资源ID，批量操作为空
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)          # 操作详情
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv4/IPv6
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    __table_args__ = (
        Index('ix_audit_logs_resource', 'resource_type', 'resource_id'),
    )
```

#### 工具函数设计

```python
# backend/app/utils/audit.py

import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.models.user import User

logger = logging.getLogger(__name__)


async def log_audit(
    db: AsyncSession,
    user: User,
    action: str,           # create/update/delete/approve/reject/import/clear
    resource_type: str,    # user/software/shared_tool/category/compliance/bank_code
    resource_id: int | None = None,
    detail: str | None = None,
    ip_address: str | None = None,
) -> None:
    """记录审计日志（轻量版，失败不影响业务）"""
    try:
        log = AuditLog(
            user_id=user.id,
            username=user.username,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail,
            ip_address=ip_address,
        )
        db.add(log)
        # 不单独 commit，由调用方的业务事务一起提交
    except Exception as e:
        # 审计日志写入失败不影响业务操作
        logger.error(f"审计日志记录失败: {e}", exc_info=True)
```

#### 获取客户端 IP 的辅助函数

在 `dependencies.py` 中或 `audit.py` 中添加：

```python
def get_client_ip(request: Request) -> str | None:
    """获取客户端真实 IP（支持反向代理）"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None
```

#### 需要记录审计的操作清单（22 → 精选 14 项关键操作）

优先记录**不可逆/高影响**操作，暂不记录查询和创建操作（创建可通过数据本身追溯）：

| # | API 端点 | action | resource_type | detail 示例 |
|---|---------|--------|---------------|-------------|
| 1 | `PUT /api/users/{id}/admin` | update | user | "设置用户 test 为管理员" / "取消用户 test 管理员权限" |
| 2 | `PUT /api/users/{id}/active` | update | user | "停用用户 test" / "激活用户 test" |
| 3 | `DELETE /api/software/{id}` | delete | software | "删除软件：XXX" |
| 4 | `DELETE /api/shared-tools/{id}` | delete | shared_tool | "删除共享工具：XXX" |
| 5 | `POST /api/shared-tools/{id}/approve` | approve | shared_tool | "审核通过：XXX" |
| 6 | `POST /api/shared-tools/{id}/reject` | reject | shared_tool | "驳回工具：XXX，原因：..." |
| 7 | `DELETE /api/categories/{id}` | delete | category | "删除分类：XXX" |
| 8 | `DELETE /api/software-compliance/{id}` | delete | compliance | "删除合规记录：XXX" |
| 9 | `PUT /api/software-compliance/applications/{id}/review` | approve/reject | compliance | "审核合规申请：XXX（通过/驳回）" |
| 10 | `DELETE /api/bank-codes/{id}` | delete | bank_code | "删除联行号：XXX" |
| 11 | `POST /api/bank-codes/batch-delete` | delete | bank_code | "批量删除联行号 N 条" |
| 12 | `DELETE /api/bank-codes/clear-all` | clear | bank_code | "清空全部联行号数据" |
| 13 | `POST /api/bank-codes/import` | import | bank_code | "导入联行号 N 条" |
| 14 | `POST /api/software-compliance/import` | import | compliance | "导入合规数据 N 条" |

> 创建和更新操作暂不记录——数据本身可以追溯变更，且管理员内部场景下这些操作影响较低。

#### 修改示例（以 `toggle_admin` 为例）

```python
# api/users.py — 修改前
@router.put("/{user_id}/admin")
async def toggle_admin(user_id: int, admin_user: User = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    ...
    user.is_admin = not user.is_admin
    await db.commit()
    return {"message": "操作成功"}

# api/users.py — 修改后
from app.utils.audit import log_audit, get_client_ip

@router.put("/{user_id}/admin")
async def toggle_admin(
    user_id: int,
    request: Request,
    admin_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    ...
    user.is_admin = not user.is_admin
    # 审计日志（与业务事务一起提交）
    await log_audit(
        db=db, user=admin_user, action="update", resource_type="user",
        resource_id=user_id, detail=f"{'设置' if user.is_admin else '取消'}用户 {user.username} 管理员权限",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "操作成功"}
```

#### 添加审计日志清理（可选）

在 `main.py` 的 `periodic_cleanup` 中添加审计日志保留策略（默认 90 天）：

```python
# 在 periodic_cleanup 中添加：
from app.models.audit_log import AuditLog

# 清理 90 天前的审计日志
audit_cutoff = now - timedelta(days=90)
await session.execute(
    delete(AuditLog).where(AuditLog.created_at < audit_cutoff)
)
await session.commit()
```

### 涉及文件清单

```
backend/app/models/audit_log.py         — 新建模型
backend/app/models/__init__.py          — 添加 AuditLog 导入
backend/app/utils/audit.py              — 新建工具函数（log_audit + get_client_ip）
backend/app/api/users.py                — 2处添加审计日志
backend/app/api/software.py             — 1处添加审计日志
backend/app/api/shared_tools.py         — 3处添加审计日志
backend/app/api/categories.py           — 1处添加审计日志
backend/app/api/software_compliance.py  — 2处添加审计日志
backend/app/api/bank_codes.py           — 4处添加审计日志
backend/app/main.py                     — 添加审计日志定期清理
backend/alembic/versions/xxx.py         — 自动生成的迁移文件
```

### 预估工时

**半天**（4小时）

---

## 总工时汇总

| 方案 | 预估工时 | 风险等级 |
|------|---------|---------|
| 一、错误信息友好化 | 2-3h | 低 — 纯字符串替换，无逻辑变更 |
| 二、并发任务限制改配置 | 0.5h | 低 — 1个常量移到配置 |
| 三、数据库索引优化 | 1h | 低 — 只加索引，不改数据 |
| 四、操作审计日志 | 4h | 中 — 新增模型+14处代码修改+迁移 |
| **合计** | **~8h** | |

## 建议实施顺序

1. **方案二**（最简单，0.5h 验证流程）
2. **方案三**（简单，1h 熟悉迁移流程）
3. **方案一**（纯替换，2-3h）
4. **方案四**（最复杂，放最后，4h）

每项实施后提交 → 部署 → 测试 → 再做下一项，避免一次性大改动。
