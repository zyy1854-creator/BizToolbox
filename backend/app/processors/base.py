from abc import ABC, abstractmethod
from typing import Callable, Optional


class FileProcessor(ABC):
    @abstractmethod
    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        ...

    def _make_report(self, progress_callback: Optional[Callable[[int, str], None]] = None):
        """创建进度报告闭包"""
        def report(progress: int, message: str = ""):
            if progress_callback:
                progress_callback(progress, message)
        return report
