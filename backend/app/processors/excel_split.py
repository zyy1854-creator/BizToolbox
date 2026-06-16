import asyncio
import os
import zipfile
import tempfile
import logging
from typing import Callable, Optional
from openpyxl import Workbook
from app.processors.base import FileProcessor
from app.utils.excel_loader import load_workbook_with_fallback
from app.utils.excel_utils import copy_sheet, copy_cell, sanitize_filename

logger = logging.getLogger(__name__)


class ExcelSplitProcessor(FileProcessor):
    """Excel 文件拆分处理器"""

    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        拆分 Excel 文件

        Args:
            input_path: 输入文件路径
            output_path: 输出 ZIP 文件路径
            progress_callback: 进度回调函数
            **kwargs: 额外参数
                - split_mode: 拆分模式
                    - 'by-sheet': 按工作表拆分
                    - 'by-rows': 按行数拆分
                    - 'by-column': 按列值拆分
                - split_param: 拆分参数
                    - by-rows: 每文件行数
                    - by-column: 列名或列索引
                - output_name: 输出文件名前缀
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get('split_mode', 'by-sheet'),
            kwargs.get('split_param'),
            kwargs.get('output_name', '拆分结果')
        )
        return output_path

    def _convert(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        split_mode: str = 'by-sheet',
        split_param=None,
        output_name: str = '拆分结果'
    ):
        report = self._make_report(progress_callback)

        if not os.path.exists(input_path):
            raise RuntimeError(f"文件不存在: {input_path}")

        logger.info(f"开始 Excel 拆分: {input_path}, 模式: {split_mode}, 参数: {split_param}")
        report(5, "加载源文件...")

        try:
            # 创建临时目录存放拆分后的文件
            with tempfile.TemporaryDirectory() as temp_dir:
                if split_mode == 'by-sheet':
                    files = self._split_by_sheet(input_path, temp_dir, output_name, report)
                elif split_mode == 'by-rows':
                    if not split_param or split_param < 1:
                        raise RuntimeError("行数参数必须大于 0")
                    files = self._split_by_rows(input_path, temp_dir, output_name, split_param, report)
                elif split_mode == 'by-column':
                    if not split_param:
                        raise RuntimeError("必须指定拆分列")
                    files = self._split_by_column(input_path, temp_dir, output_name, split_param, report)
                else:
                    raise RuntimeError(f"未知的拆分模式: {split_mode}")

                logger.info(f"拆分完成，生成 {len(files)} 个文件")
                report(90, "打包文件...")
                # 打包为 ZIP
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in files:
                        arcname = os.path.basename(file_path)
                        zipf.write(file_path, arcname)

                logger.info(f"Excel 拆分完成: {output_path}")
                report(100, "拆分完成")

        except Exception as e:
            logger.error(f"Excel 拆分失败: {str(e)}", exc_info=True)
            raise RuntimeError("Excel 拆分失败，请检查文件和数据格式")

    def _split_by_sheet(self, input_path: str, temp_dir: str, output_name: str, report) -> list:
        """按工作表拆分"""
        wb = load_workbook_with_fallback(input_path)
        files = []
        sheet_count = len(wb.sheetnames)

        try:
            for i, sheet_name in enumerate(wb.sheetnames):
                progress = 10 + int((i / sheet_count) * 70)
                report(progress, f"拆分工作表 {i + 1}/{sheet_count}: {sheet_name}")

                source_sheet = wb[sheet_name]

                # 创建新工作簿
                new_wb = Workbook()
                new_ws = new_wb.active
                new_ws.title = sheet_name

                # 复制工作表内容
                copy_sheet(source_sheet, new_ws)

                # 保存文件
                safe_name = sanitize_filename(sheet_name)
                file_path = os.path.join(temp_dir, f"{output_name}_{safe_name}.xlsx")
                new_wb.save(file_path)
                new_wb.close()
                files.append(file_path)

        finally:
            wb.close()

        return files

    def _split_by_rows(self, input_path: str, temp_dir: str, output_name: str, rows_per_file: int, report) -> list:
        """按行数拆分"""
        wb = load_workbook_with_fallback(input_path)
        files = []

        try:
            source_sheet = wb.active
            total_rows = source_sheet.max_row - 1  # 减去标题行

            if total_rows <= 0:
                raise RuntimeError("文件没有数据")

            # 获取标题行
            header_row = list(source_sheet.iter_rows(min_row=1, max_row=1))[0]

            file_index = 1
            current_row = 2  # 从第二行开始（跳过标题）
            file_count = (total_rows + rows_per_file - 1) // rows_per_file

            while current_row <= source_sheet.max_row:
                progress = 10 + int(((file_index - 1) / file_count) * 70)
                report(progress, f"生成文件 {file_index}/{file_count}")

                # 创建新工作簿
                new_wb = Workbook()
                new_ws = new_wb.active
                new_ws.title = "数据"

                # 复制标题行
                for col_idx, cell in enumerate(header_row, 1):
                    copy_cell(cell, new_ws.cell(row=1, column=col_idx))

                # 复制数据行
                target_row = 2
                for _ in range(rows_per_file):
                    if current_row > source_sheet.max_row:
                        break

                    source_row = list(source_sheet.iter_rows(min_row=current_row, max_row=current_row))[0]
                    for col_idx, cell in enumerate(source_row, 1):
                        copy_cell(cell, new_ws.cell(row=target_row, column=col_idx))

                    current_row += 1
                    target_row += 1

                # 保存文件
                file_path = os.path.join(temp_dir, f"{output_name}_{file_index}.xlsx")
                new_wb.save(file_path)
                new_wb.close()
                files.append(file_path)
                file_index += 1

        finally:
            wb.close()

        return files

    def _split_by_column(self, input_path: str, temp_dir: str, output_name: str, column_name: str, report) -> list:
        """按列值拆分"""
        wb = load_workbook_with_fallback(input_path)
        files = []

        try:
            source_sheet = wb.active

            # 获取标题行
            header_row = list(source_sheet.iter_rows(min_row=1, max_row=1))[0]

            # 查找拆分列
            split_col_idx = None
            for col_idx, cell in enumerate(header_row, 1):
                if cell.value == column_name:
                    split_col_idx = col_idx
                    break

            if split_col_idx is None:
                raise RuntimeError(f"未找到列: {column_name}")

            # 按列值分组
            groups = {}
            for row in source_sheet.iter_rows(min_row=2):
                col_value = row[split_col_idx - 1].value
                if col_value is None:
                    col_value = "空值"

                # 转换为字符串作为键
                col_value_str = str(col_value)

                if col_value_str not in groups:
                    groups[col_value_str] = []
                groups[col_value_str].append(row)

            # 生成拆分文件
            group_count = len(groups)
            for i, (col_value, rows) in enumerate(groups.items()):
                progress = 10 + int((i / group_count) * 70)
                report(progress, f"生成文件 {i + 1}/{group_count}: {col_value}")

                # 创建新工作簿
                new_wb = Workbook()
                new_ws = new_wb.active
                new_ws.title = "数据"

                # 复制标题行
                for col_idx, cell in enumerate(header_row, 1):
                    copy_cell(cell, new_ws.cell(row=1, column=col_idx))

                # 复制数据行
                for row_idx, row in enumerate(rows, 2):
                    for col_idx, cell in enumerate(row, 1):
                        copy_cell(cell, new_ws.cell(row=row_idx, column=col_idx))

                # 保存文件
                safe_name = sanitize_filename(col_value)
                file_path = os.path.join(temp_dir, f"{output_name}_{safe_name}.xlsx")
                new_wb.save(file_path)
                new_wb.close()
                files.append(file_path)

        finally:
            wb.close()

        return files
