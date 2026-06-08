import os
import uuid
import asyncio
from datetime import datetime
from typing import Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

# 最大并发转换任务数（适合 2GB 内存）
MAX_CONCURRENT_TASKS = 2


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


class TaskManager:
    def __init__(self, max_concurrent: int = MAX_CONCURRENT_TASKS):
        self._tasks: dict[str, ConversionTask] = {}
        self._progress_callbacks: dict[str, list[Callable]] = {}
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._active_count = 0
        self._max_concurrent = max_concurrent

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
        self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[ConversionTask]:
        return self._tasks.get(task_id)

    def update_progress(self, task_id: str, progress: int, message: str = ""):
        task = self._tasks.get(task_id)
        if task:
            task.progress = min(100, max(0, progress))
            task.message = message
            if progress > 0:
                task.status = TaskStatus.PROCESSING
            for callback in self._progress_callbacks.get(task_id, []):
                try:
                    callback(progress, message)
                except Exception as e:
                    logger.error(f"Progress callback error: {e}")

    def complete_task(self, task_id: str, success: bool, error: Optional[str] = None):
        task = self._tasks.get(task_id)
        if task:
            task.status = TaskStatus.COMPLETED if success else TaskStatus.FAILED
            task.progress = 100 if success else task.progress
            task.error = error
            task.completed_at = datetime.now()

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
        now = datetime.now()
        to_remove = []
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
                except Exception:
                    pass


task_manager = TaskManager()
