import asyncio
import os
import logging
from typing import Callable, Optional, Union, List
import fitz
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)


class PdfMergeProcessor(FileProcessor):
    """PDF 文件合并处理器"""

    async def process(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        合并 PDF 文件

        Args:
            input_path: 单个文件路径或文件路径列表
            output_path: 输出文件路径
            progress_callback: 进度回调函数
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback
        )
        return output_path

    def _convert(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ):
        report = self._make_report(progress_callback)

        if isinstance(input_path, str):
            input_paths = [input_path]
        else:
            input_paths = input_path

        if not input_paths:
            raise RuntimeError("没有输入文件")

        if len(input_paths) < 2:
            raise RuntimeError("至少需要 2 个文件进行合并")

        logger.info(f"开始 PDF 合并: {len(input_paths)} 个文件")
        report(5, f"准备合并 {len(input_paths)} 个文件...")

        output_doc = fitz.open()

        try:
            total = len(input_paths)
            for i, file_path in enumerate(input_paths):
                progress = 10 + int((i / total) * 80)
                report(progress, f"处理文件 {i + 1}/{total}: {os.path.basename(file_path)}")

                if not os.path.exists(file_path):
                    raise RuntimeError(f"文件不存在: {file_path}")

                doc = fitz.open(file_path)
                output_doc.insert_pdf(doc)
                doc.close()

            report(90, "保存输出文件...")
            output_doc.save(output_path)
            report(100, "合并完成")
            logger.info(f"PDF 合并完成: {output_path}")

        except Exception as e:
            logger.error(f"PDF 合并失败: {str(e)}", exc_info=True)
            raise RuntimeError(f"合并失败: {str(e)}")
        finally:
            output_doc.close()
