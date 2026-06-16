import asyncio
import subprocess
import os
import shutil
import threading
import logging
from typing import Callable, Optional
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)

# LibreOffice 并发锁（线程安全）
_libreoffice_lock = threading.Lock()


def check_libreoffice_available() -> tuple[bool, str]:
    """检查 LibreOffice 是否可用"""
    # 常见的 LibreOffice 命令名
    commands = ["libreoffice", "soffice", "libreoffice7.x"]

    for cmd in commands:
        if shutil.which(cmd):
            return True, cmd

    # Windows 常见路径
    windows_paths = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in windows_paths:
        if os.path.exists(path):
            return True, path

    return False, ""


class WordToPdfProcessor(FileProcessor):
    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        loop = asyncio.get_running_loop()

        # 检查 LibreOffice 是否可用
        available, cmd = await loop.run_in_executor(None, check_libreoffice_available)
        if not available:
            if progress_callback:
                progress_callback(0, "错误：未安装 LibreOffice，无法转换 Word 文档")
            raise RuntimeError("未安装 LibreOffice，请先安装 LibreOffice 以支持 Word 转 PDF 功能")

        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            cmd
        )
        return output_path

    def _convert(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        libreoffice_cmd: str = "libreoffice"
    ):
        report = self._make_report(progress_callback)

        report(10, "准备转换文档...")

        input_dir = os.path.dirname(input_path)
        input_name = os.path.basename(input_path)
        base_name = os.path.splitext(input_name)[0]

        report(20, "启动 LibreOffice...")

        # 使用锁确保同一时间只有一个 LibreOffice 转换
        with _libreoffice_lock:
            try:
                result = subprocess.run(
                    [libreoffice_cmd, "--headless", "--convert-to", "pdf", "--outdir", input_dir, input_path],
                    check=True,
                    timeout=120,
                    capture_output=True,
                )
            except subprocess.TimeoutExpired:
                report(0, "转换超时")
                raise RuntimeError("转换超时，请重试")
            except subprocess.CalledProcessError as e:
                error_msg = e.stderr.decode() if e.stderr else str(e)
                logger.error(f"LibreOffice 转换失败: {error_msg}", exc_info=True)
                report(0, "转换失败")
                raise RuntimeError("Word 转 PDF 转换失败，请检查文件是否损坏")
            except FileNotFoundError:
                report(0, "LibreOffice 未找到")
                raise RuntimeError("未安装 LibreOffice，请先安装 LibreOffice")

        report(80, "整理输出文件...")

        actual_output = os.path.join(input_dir, base_name + ".pdf")
        if os.path.exists(actual_output) and actual_output != output_path:
            shutil.move(actual_output, output_path)

        if not os.path.exists(output_path):
            raise RuntimeError("PDF文件生成失败")

        report(100, "转换完成")
