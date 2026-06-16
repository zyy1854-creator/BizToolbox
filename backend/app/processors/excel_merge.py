import asyncio
import os
import logging
from typing import Callable, Optional, Union, List
from openpyxl import Workbook
from app.processors.base import FileProcessor
from app.utils.excel_loader import load_workbook_with_fallback
from app.utils.excel_utils import copy_sheet, copy_cell, ensure_unique_sheet_name

logger = logging.getLogger(__name__)


class ExcelMergeProcessor(FileProcessor):
    """Excel 文件合并处理器"""

    async def process(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        合并 Excel 文件

        Args:
            input_path: 单个文件路径或文件路径列表
            output_path: 输出文件路径
            progress_callback: 进度回调函数
            **kwargs: 额外参数
                - merge_mode: 合并模式
                    - 'multi-sheet': 多文件合并为一个工作簿的多个工作表
                    - 'single-sheet': 多文件合并为一个工作表
                    - 'sheets-to-one': 单文件内多工作表合并为一个工作表
                - keep_headers: 表头处理方式
                    - 'first': 仅保留第一个表头
                    - 'all': 保留所有表头
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get('merge_mode', 'multi-sheet'),
            kwargs.get('keep_headers', 'first')
        )
        return output_path

    def _convert(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        merge_mode: str = 'multi-sheet',
        keep_headers: str = 'first'
    ):
        report = self._make_report(progress_callback)

        # 统一处理为列表
        if isinstance(input_path, str):
            input_paths = [input_path]
        else:
            input_paths = input_path

        if not input_paths:
            raise RuntimeError("没有输入文件")

        logger.info(f"开始 Excel 合并: {len(input_paths)} 个文件, 模式: {merge_mode}")
        report(5, f"准备合并 {len(input_paths)} 个文件...")

        try:
            if merge_mode == 'multi-sheet':
                self._merge_multi_sheet(input_paths, output_path, report)
            elif merge_mode == 'single-sheet':
                self._merge_single_sheet(input_paths, output_path, report, keep_headers)
            elif merge_mode == 'sheets-to-one':
                if len(input_paths) != 1:
                    raise RuntimeError("单文件多工作表合并模式只能处理一个文件")
                self._merge_sheets_to_one(input_paths[0], output_path, report, keep_headers)
            else:
                raise RuntimeError(f"未知的合并模式: {merge_mode}")

            logger.info(f"Excel 合并完成: {output_path}")
            report(100, "合并完成")

        except Exception as e:
            logger.error(f"Excel 合并失败: {str(e)}", exc_info=True)
            raise RuntimeError("Excel 合并失败，请检查文件格式是否一致")

    def _merge_multi_sheet(self, input_paths: List[str], output_path: str, report):
        """多文件合并为一个工作簿的多个工作表"""
        output_wb = Workbook()
        # 移除默认工作表
        if 'Sheet' in output_wb.sheetnames:
            del output_wb['Sheet']

        total = len(input_paths)
        for i, file_path in enumerate(input_paths):
            progress = 10 + int((i / total) * 80)
            report(progress, f"处理文件 {i + 1}/{total}: {os.path.basename(file_path)}")

            if not os.path.exists(file_path):
                raise RuntimeError(f"文件不存在: {file_path}")

            wb = load_workbook_with_fallback(file_path)

            try:
                # 复制每个工作表
                for sheet_name in wb.sheetnames:
                    source_sheet = wb[sheet_name]

                    # 从临时文件名中提取原始文件名
                    # 临时文件格式: {uid}_{i}_{原始文件名}
                    filename = os.path.basename(file_path)
                    parts = filename.split('_', 2)
                    if len(parts) >= 3:
                        base_name = os.path.splitext(parts[2])[0]
                    else:
                        base_name = os.path.splitext(filename)[0]

                    new_sheet_name = f"{base_name}_{sheet_name}"
                    # 确保名称唯一且不超过 31 字符
                    new_sheet_name = ensure_unique_sheet_name(output_wb, new_sheet_name)

                    target_sheet = output_wb.create_sheet(title=new_sheet_name)
                    copy_sheet(source_sheet, target_sheet)

            finally:
                wb.close()

        report(90, "保存输出文件...")
        output_wb.save(output_path)
        output_wb.close()

    def _merge_single_sheet(self, input_paths: List[str], output_path: str, report, keep_headers: str = 'first'):
        """多文件合并为一个工作表

        Args:
            keep_headers: 'first' 仅保留第一个表头, 'all' 保留所有表头
        """
        output_wb = Workbook()
        output_sheet = output_wb.active
        output_sheet.title = "合并数据"

        current_row = 1
        header_row = None
        total = len(input_paths)

        for i, file_path in enumerate(input_paths):
            progress = 10 + int((i / total) * 80)
            report(progress, f"处理文件 {i + 1}/{total}: {os.path.basename(file_path)}")

            if not os.path.exists(file_path):
                raise RuntimeError(f"文件不存在: {file_path}")

            wb = load_workbook_with_fallback(file_path)

            try:
                source_sheet = wb.active

                for row_idx, row in enumerate(source_sheet.iter_rows(), 1):
                    if row_idx == 1:
                        # 处理表头行
                        if i == 0:
                            # 第一个文件，保存表头
                            header_row = [cell.value for cell in row]
                            for col_idx, cell in enumerate(row, 1):
                                copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                            current_row += 1
                        else:
                            # 后续文件
                            current_header = [cell.value for cell in row]

                            # 规范化比较：忽略 None 和空字符串的差异，去除字符串空格
                            def normalize_header(value):
                                if value is None:
                                    return ''
                                if isinstance(value, str):
                                    return value.strip()
                                return str(value)

                            normalized_current = [normalize_header(v) for v in current_header]
                            normalized_saved = [normalize_header(v) for v in header_row]

                            # 检查列数是否一致
                            if len(current_header) != len(header_row):
                                raise RuntimeError(f"文件 {os.path.basename(file_path)} 的列数与第一个文件不一致")

                            # 比较列名集合（忽略顺序）
                            if set(normalized_current) != set(normalized_saved):
                                raise RuntimeError(f"文件 {os.path.basename(file_path)} 的列名与第一个文件不一致")

                            # 如果保留所有表头，则复制
                            if keep_headers == 'all':
                                for col_idx, cell in enumerate(row, 1):
                                    copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                                current_row += 1
                    else:
                        # 复制数据行
                        for col_idx, cell in enumerate(row, 1):
                            copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                        current_row += 1

            finally:
                wb.close()

        report(90, "保存输出文件...")
        output_wb.save(output_path)
        output_wb.close()

    def _merge_sheets_to_one(self, input_path: str, output_path: str, report, keep_headers: str = 'first'):
        """单文件内多工作表合并为一个工作表

        Args:
            keep_headers: 'first' 仅保留第一个表头, 'all' 保留所有表头
        """
        report(10, "加载源文件...")
        wb = load_workbook_with_fallback(input_path)

        try:
            output_wb = Workbook()
            output_sheet = output_wb.active
            output_sheet.title = "合并数据"

            current_row = 1
            header_row = None
            sheet_count = len(wb.sheetnames)

            for i, sheet_name in enumerate(wb.sheetnames):
                progress = 20 + int((i / sheet_count) * 60)
                report(progress, f"处理工作表 {i + 1}/{sheet_count}: {sheet_name}")

                source_sheet = wb[sheet_name]

                for row_idx, row in enumerate(source_sheet.iter_rows(), 1):
                    if row_idx == 1:
                        # 处理表头行
                        if i == 0:
                            # 第一个工作表，保存表头
                            header_row = [cell.value for cell in row]
                            for col_idx, cell in enumerate(row, 1):
                                copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                            current_row += 1
                        else:
                            # 后续工作表
                            current_header = [cell.value for cell in row]
                            if current_header != header_row:
                                raise RuntimeError(f"工作表 '{sheet_name}' 的列结构与第一个工作表不一致")

                            # 如果保留所有表头，则复制
                            if keep_headers == 'all':
                                for col_idx, cell in enumerate(row, 1):
                                    copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                                current_row += 1
                    else:
                        # 复制数据行
                        for col_idx, cell in enumerate(row, 1):
                            copy_cell(cell, output_sheet.cell(row=current_row, column=col_idx))
                        current_row += 1

            report(90, "保存输出文件...")
            output_wb.save(output_path)
            output_wb.close()

        finally:
            wb.close()
