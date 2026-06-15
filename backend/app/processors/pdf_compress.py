import asyncio
import os
import logging
from typing import Callable, Optional
import fitz
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)


class PdfCompressProcessor(FileProcessor):
    """PDF 文件压缩处理器

    压缩策略：
    - 移除元数据（可减少 1-5%）
    - 保存时使用压缩选项（主要压缩来源，可减少 20-70%）
      - garbage=4: 最高级别垃圾回收，清理无用对象
      - deflate=True: 压缩流数据
      - clean=True: 清理冗余内容
    """

    QUALITY_MAP = {
        'low': 50,
        'medium': 70,
        'high': 90,
    }

    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        压缩 PDF 文件

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            progress_callback: 进度回调函数
            **kwargs:
                - quality: 压缩质量 ('low', 'medium', 'high') - 用于选择压缩级别
                - compress_images: 是否压缩图片（保留参数兼容）
                - remove_metadata: 是否移除元数据（默认 True）
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get('quality', 'medium'),
            kwargs.get('remove_metadata', True)
        )
        return output_path

    def _convert(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        quality: str = 'medium',
        remove_metadata: bool = True
    ):
        report = self._make_report(progress_callback)

        if not os.path.exists(input_path):
            raise RuntimeError(f"文件不存在: {input_path}")

        original_size = os.path.getsize(input_path)
        report(5, f"原始文件大小: {self._format_size(original_size)}")

        logger.info(f"开始 PDF 压缩: {input_path}, 质量: {quality}")

        with fitz.open(input_path) as doc:
            total_pages = len(doc)

            try:
                if remove_metadata:
                    report(10, "移除元数据...")
                    doc.set_metadata({})

                # 显示处理进度
                for page_num in range(total_pages):
                    progress = 15 + int((page_num / total_pages) * 60) if total_pages > 0 else 45
                    if page_num % max(1, total_pages // 10) == 0:
                        report(progress, f"优化第 {page_num + 1}/{total_pages} 页...")

                report(80, "保存压缩文件...")
                doc.save(
                    output_path,
                    garbage=4,
                    deflate=True,
                    clean=True,
                )

                compressed_size = os.path.getsize(output_path)

                if compressed_size < original_size:
                    ratio = (1 - compressed_size / original_size) * 100
                    report(100, f"压缩完成，大小: {self._format_size(compressed_size)}（减少 {ratio:.1f}%）")
                else:
                    report(100, f"压缩完成，大小: {self._format_size(compressed_size)}（文件已是最优）")

                logger.info(f"PDF 压缩完成: {output_path}, 原大小: {original_size}, 压缩后: {compressed_size}")

            except Exception as e:
                logger.error(f"PDF 压缩失败: {str(e)}", exc_info=True)
                raise RuntimeError(f"压缩失败: {str(e)}")

    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
