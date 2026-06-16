import os
import uuid
import asyncio
import json
import threading
from datetime import datetime, timezone
from typing import Optional, Callable, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)

# 任务持久化文件路径
TASK_STORAGE_FILE = Path("data/tasks.json")


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ConversionTask:
    id: str
    processor_name: str
    input_path: str
    output_path: str
    original_filename: str = ""  # 原始文件名，用于下载时命名
    user_id: Optional[int] = None  # 任务所属用户 ID
    status: TaskStatus = TaskStatus.PENDING
    progress: int = 0
    message: str = ""
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    kwargs: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """转换为可序列化的字典"""
        return {
            "id": self.id,
            "processor_name": self.processor_name,
            "input_path": self.input_path,
            "output_path": self.output_path,
            "original_filename": self.original_filename,
            "user_id": self.user_id,
            "status": self.status.value,
            "progress": self.progress,
            "message": self.message,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "kwargs": self.kwargs,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ConversionTask":
        """从字典创建任务"""
        data["status"] = TaskStatus(data["status"])
        if data.get("created_at"):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if data.get("completed_at"):
            data["completed_at"] = datetime.fromisoformat(data["completed_at"])
        return cls(**data)


class TaskManager:
    def __init__(self, max_concurrent: Optional[int] = None):
        if max_concurrent is None:
            max_concurrent = get_settings().max_concurrent_tasks
        # 防止配置错误导致死锁（Semaphore(0) 会永久阻塞）
        if max_concurrent < 1:
            logger.warning(f"max_concurrent_tasks={max_concurrent} 无效，已重置为 1")
            max_concurrent = 1
        self._tasks: dict[str, ConversionTask] = {}
        self._progress_callbacks: dict[str, list[Callable]] = {}
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._active_count = 0
        self._max_concurrent = max_concurrent
        # 使用线程锁保护共享状态（适用于混合同步/异步环境）
        self._lock = threading.RLock()
        self._load_tasks()  # 启动时加载未完成任务

    @property
    def active_count(self) -> int:
        """当前正在执行的任务数"""
        return self._active_count

    @property
    def can_accept_task(self) -> bool:
        """是否可以接受新任务"""
        return self._active_count < self._max_concurrent

    async def acquire_slot(self):
        """获取任务槽位，用于并发控制"""
        await self._semaphore.acquire()
        self._active_count += 1

    def release_slot(self):
        """释放任务槽位"""
        self._active_count -= 1
        self._semaphore.release()

    def create_task(self, processor_name: str, input_path: str, output_path: str, original_filename: str = "", user_id: Optional[int] = None, **kwargs) -> ConversionTask:
        task_id = uuid.uuid4().hex[:12]
        task = ConversionTask(
            id=task_id,
            processor_name=processor_name,
            input_path=input_path,
            output_path=output_path,
            original_filename=original_filename,
            user_id=user_id,
            kwargs=kwargs
        )
        with self._lock:
            self._tasks[task_id] = task
            self._save_tasks()
        return task

    def get_task(self, task_id: str) -> Optional[ConversionTask]:
        with self._lock:
            return self._tasks.get(task_id)

    def update_progress(self, task_id: str, progress: int, message: str = ""):
        with self._lock:
            task = self._tasks.get(task_id)
            if task:
                task.progress = min(100, max(0, progress))
                task.message = message
                if progress > 0:
                    task.status = TaskStatus.PROCESSING
                callbacks = self._progress_callbacks.get(task_id, [])[:]

        # 在锁外执行回调，避免死锁
        if task:
            for callback in callbacks:
                try:
                    callback(progress, message)
                except Exception as e:
                    logger.error(f"Progress callback error: {e}")

    def complete_task(self, task_id: str, success: bool, error: Optional[str] = None):
        with self._lock:
            task = self._tasks.get(task_id)
            if task:
                task.status = TaskStatus.COMPLETED if success else TaskStatus.FAILED
                task.progress = 100 if success else task.progress
                task.error = error
                task.completed_at = datetime.now(timezone.utc)
                self._save_tasks()

    def register_progress_callback(self, task_id: str, callback: Callable):
        if task_id not in self._progress_callbacks:
            self._progress_callbacks[task_id] = []
        self._progress_callbacks[task_id].append(callback)

    def unregister_progress_callback(self, task_id: str, callback: Callable):
        if task_id in self._progress_callbacks:
            try:
                self._progress_callbacks[task_id].remove(callback)
            except ValueError:
                pass

    def cleanup_old_tasks(self, max_age_hours: int = 24):
        now = datetime.now(timezone.utc)
        to_remove = []
        with self._lock:
            for task_id, task in self._tasks.items():
                if task.completed_at:
                    age = (now - task.completed_at).total_seconds() / 3600
                    if age > max_age_hours:
                        to_remove.append(task_id)
            for task_id in to_remove:
                task = self._tasks.pop(task_id, None)
                if task:
                    try:
                        if os.path.exists(task.input_path):
                            os.remove(task.input_path)
                        if os.path.exists(task.output_path):
                            os.remove(task.output_path)
                    except Exception as e:
                        logger.warning(f"清理任务文件失败: {e}")
            if to_remove:
                self._save_tasks()

    def _load_tasks(self):
        """从文件加载未完成任务"""
        if TASK_STORAGE_FILE.exists():
            try:
                with open(TASK_STORAGE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                loaded_count = 0
                for task_id, task_data in data.items():
                    try:
                        task = ConversionTask.from_dict(task_data)
                        # 只恢复未完成的任务
                        if task.status in (TaskStatus.PENDING, TaskStatus.PROCESSING):
                            # 重置为 PENDING，因为之前的处理可能被中断
                            task.status = TaskStatus.PENDING
                            task.progress = 0
                            task.message = "服务重启，等待重新处理"
                            self._tasks[task_id] = task
                            loaded_count += 1
                    except Exception as e:
                        logger.warning(f"加载任务 {task_id} 失败: {e}")
                if loaded_count > 0:
                    logger.info(f"从持久化文件恢复了 {loaded_count} 个未完成任务")
            except Exception as e:
                logger.error(f"加载任务文件失败: {e}")

    def _save_tasks(self):
        """保存任务到文件"""
        try:
            TASK_STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
            data = {
                task_id: task.to_dict()
                for task_id, task in self._tasks.items()
            }
            with open(TASK_STORAGE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存任务文件失败: {e}")


task_manager = TaskManager()
