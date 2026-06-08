import asyncio
import os
import zipfile
import tempfile
import logging
from typing import Callable, Optional
import fitz
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)


class PdfSplitProcessor(FileProcessor):
    """PDF 文件拆分处理器"""

    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        拆分 PDF 文件

        Args:
            input_path: 输入文件路径
            output_path: 输出 ZIP 文件路径
            progress_callback: 进度回调函数
            **kwargs:
                - split_mode: 拆分模式
                    - 'by-pages': 按页数拆分（每 N 页一个文件）
                    - 'by-range': 按范围拆分（自定义页码范围）
                    - 'extract': 提取指定页
                - split_param: 拆分参数
                    - by-pages: 每文件页数（整数）
                    - by-range: 页码范围列表，如 "1-5,10-15,20"
                    - extract: 页码列表，如 "1,3,5,7"
                - output_name: 输出文件名前缀
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get('split_mode', 'by-pages'),
            kwargs.get('split_param', 1),
            kwargs.get('output_name', '拆分结果')
        )
        return output_path

    def _convert(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        split_mode: str = 'by-pages',
        split_param=1,
        output_name: str = '拆分结果'
    ):
        report = self._make_report(progress_callback)

        if not os.path.exists(input_path):
            raise RuntimeError(f"文件不存在: {input_path}")

        logger.info(f"开始 PDF 拆分: {input_path}, 模式: {split_mode}")
        report(5, "加载 PDF 文件...")

        doc = fitz.open(input_path)
        total_pages = len(doc)

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                if split_mode == 'by-pages':
                    pages_per_file = int(split_param) if split_param else 1
                    files = self._split_by_pages(doc, temp_dir, output_name, pages_per_file, total_pages, report)
                elif split_mode == 'by-range':
                    files = self._split_by_range(doc, temp_dir, output_name, str(split_param), total_pages, report)
                elif split_mode == 'extract':
                    files = self._extract_pages(doc, temp_dir, output_name, str(split_param), total_pages, report)
                else:
                    raise RuntimeError(f"未知的拆分模式: {split_mode}")

                logger.info(f"拆分完成，生成 {len(files)} 个文件")
                report(90, "打包文件...")
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in files:
                        zipf.write(file_path, os.path.basename(file_path))

                report(100, "拆分完成")

        except Exception as e:
            logger.error(f"PDF 拆分失败: {str(e)}", exc_info=True)
            raise RuntimeError(f"拆分失败: {str(e)}")
        finally:
            doc.close()

    def _split_by_pages(self, doc, temp_dir: str, output_name: str, pages_per_file: int, total_pages: int, report) -> list:
        """按页数拆分"""
        if pages_per_file < 1:
            raise RuntimeError("每文件页数必须大于 0")

        files = []
        file_count = (total_pages + pages_per_file - 1) // pages_per_file

        for i in range(file_count):
            progress = 10 + int((i / file_count) * 75)
            start_page = i * pages_per_file
            end_page = min((i + 1) * pages_per_file, total_pages)
            report(progress, f"生成文件 {i + 1}/{file_count}（第 {start_page + 1}-{end_page} 页）")

            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start_page, to_page=end_page - 1)
            file_path = os.path.join(temp_dir, f"{output_name}_{i + 1}.pdf")
            new_doc.save(file_path)
            new_doc.close()
            files.append(file_path)

        return files

    def _split_by_range(self, doc, temp_dir: str, output_name: str, range_str: str, total_pages: int, report) -> list:
        """按范围拆分，如 '1-5,10-15,20'"""
        ranges = self._parse_ranges(range_str, total_pages)
        files = []

        for i, (start, end) in enumerate(ranges):
            progress = 10 + int((i / len(ranges)) * 75)
            report(progress, f"生成文件 {i + 1}/{len(ranges)}（第 {start}-{end} 页）")

            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start - 1, to_page=end - 1)
            file_path = os.path.join(temp_dir, f"{output_name}_{i + 1}.pdf")
            new_doc.save(file_path)
            new_doc.close()
            files.append(file_path)

        return files

    def _extract_pages(self, doc, temp_dir: str, output_name: str, page_list_str: str, total_pages: int, report) -> list:
        """提取指定页，如 '1,3,5,7'"""
        pages = self._parse_page_list(page_list_str, total_pages)
        files = []

        for i, page_num in enumerate(pages):
            progress = 10 + int((i / len(pages)) * 75)
            report(progress, f"提取第 {page_num} 页")

            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=page_num - 1, to_page=page_num - 1)
            file_path = os.path.join(temp_dir, f"{output_name}_第{page_num}页.pdf")
            new_doc.save(file_path)
            new_doc.close()
            files.append(file_path)

        return files

    def _parse_ranges(self, range_str: str, total_pages: int) -> list:
        """解析页码范围字符串，如 '1-5,10-15,20'"""
        ranges = []
        for part in range_str.split(','):
            part = part.strip()
            if '-' in part:
                start, end = part.split('-')
                start, end = int(start.strip()), int(end.strip())
                if start < 1 or end > total_pages or start > end:
                    raise RuntimeError(f"无效的页码范围: {part}（总页数: {total_pages}）")
                ranges.append((start, end))
            else:
                page = int(part)
                if page < 1 or page > total_pages:
                    raise RuntimeError(f"无效的页码: {part}（总页数: {total_pages}）")
                ranges.append((page, page))
        return ranges

    def _parse_page_list(self, page_list_str: str, total_pages: int) -> list:
        """解析页码列表字符串，如 '1,3,5,7'"""
        pages = []
        for part in page_list_str.split(','):
            page = int(part.strip())
            if page < 1 or page > total_pages:
                raise RuntimeError(f"无效的页码: {page}（总页数: {total_pages}）")
            pages.append(page)
        return sorted(set(pages))
