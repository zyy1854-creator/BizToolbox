"""Excel 格式转换处理器"""
import asyncio
import os
import zipfile
import tempfile
import logging
from typing import Callable, Optional, List
from openpyxl import Workbook
from openpyxl.styles import Font
import xlrd
import xlwt
from app.processors.base import FileProcessor
from app.utils.excel_loader import load_workbook_with_fallback

logger = logging.getLogger(__name__)


class ExcelConvertProcessor(FileProcessor):
    """Excel 格式转换处理器"""

    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        """
        批量转换 Excel 文件格式

        Args:
            input_path: 输入文件路径（兼容单文件模式）
            output_path: 输出 ZIP 文件路径
            progress_callback: 进度回调函数
            **kwargs: 额外参数
                - convert_mode: 'xls-to-xlsx' | 'xlsx-to-xls'
                - input_paths: 多文件路径列表
                - output_name: 输出文件名前缀
        """
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get('convert_mode', 'xls-to-xlsx'),
            kwargs.get('input_paths', [input_path]),
            kwargs.get('output_name', '转换结果')
        )
        return output_path

    def _convert(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        convert_mode: str = 'xls-to-xlsx',
        input_paths: List[str] = None,
        output_name: str = '转换结果'
    ):
        def report(progress: int, message: str):
            if progress_callback:
                progress_callback(progress, message)

        if input_paths is None:
            input_paths = [input_path]

        if not input_paths:
            raise RuntimeError("没有输入文件")

        if convert_mode == 'xls-to-xlsx':
            target_ext = '.xlsx'
            source_ext = '.xls'
        elif convert_mode == 'xlsx-to-xls':
            target_ext = '.xls'
            source_ext = '.xlsx'
        else:
            raise RuntimeError(f"未知的转换模式: {convert_mode}")

        logger.info(f"开始 Excel 格式转换: {len(input_paths)} 个文件, 模式: {convert_mode}")
        report(5, f"准备转换 {len(input_paths)} 个文件...")

        # 仅在单文件时使用用户指定的输出名称
        use_output_name = output_name if len(input_paths) == 1 else None

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                converted_files = []
                total = len(input_paths)

                for i, file_path in enumerate(input_paths):
                    progress = 10 + int((i / total) * 80)
                    report(progress, f"转换文件 {i + 1}/{total}: {os.path.basename(file_path)}")

                    if not os.path.exists(file_path):
                        logger.warning(f"文件不存在: {file_path}")
                        continue

                    try:
                        if convert_mode == 'xls-to-xlsx':
                            output_file = self._xls_to_xlsx(file_path, temp_dir, use_output_name)
                        else:
                            output_file = self._xlsx_to_xls(file_path, temp_dir, use_output_name)

                        if output_file and os.path.exists(output_file):
                            converted_files.append(output_file)
                            logger.info(f"转换成功: {file_path} -> {output_file}")
                    except Exception as e:
                        logger.error(f"转换失败 {file_path}: {str(e)}", exc_info=True)

                if not converted_files:
                    raise RuntimeError("没有文件转换成功")

                logger.info(f"转换完成，生成 {len(converted_files)} 个文件")
                report(90, "打包文件...")

                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in converted_files:
                        arcname = os.path.basename(file_path)
                        zipf.write(file_path, arcname)

                logger.info(f"Excel 格式转换完成: {output_path}")
                report(100, "转换完成")

        except Exception as e:
            logger.error(f"Excel 格式转换失败: {str(e)}", exc_info=True)
            raise RuntimeError("Excel 格式转换失败，请检查文件是否损坏")

    def _xls_to_xlsx(self, file_path: str, output_dir: str, output_name: str = None) -> str:
        """将 .xls 文件转换为 .xlsx"""
        wb = load_workbook_with_fallback(file_path)

        # 如果指定了输出名称则使用，否则使用原文件名
        if output_name:
            base_name = output_name
        else:
            base_name = os.path.splitext(os.path.basename(file_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}.xlsx")

        try:
            wb.save(output_file)
            return output_file
        finally:
            wb.close()

    def _xlsx_to_xls(self, file_path: str, output_dir: str, output_name: str = None) -> str:
        """将 .xlsx 文件转换为 .xls（使用 xlwt）"""
        # 先用 openpyxl 读取
        wb = load_workbook_with_fallback(file_path)

        try:
            # 创建 xlwt 工作簿
            xls_wb = xlwt.Workbook(encoding='utf-8')

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                xls_ws = xls_wb.add_sheet(sheet_name, cell_overwrite_ok=True)

                for row in ws.iter_rows():
                    for cell in row:
                        if cell.value is not None:
                            xls_ws.write(
                                cell.row - 1,
                                cell.column - 1,
                                cell.value
                            )

            # 如果指定了输出名称则使用，否则使用原文件名
            if output_name:
                base_name = output_name
            else:
                base_name = os.path.splitext(os.path.basename(file_path))[0]
            output_file = os.path.join(output_dir, f"{base_name}.xls")
            xls_wb.save(output_file)
            return output_file

        finally:
            wb.close()
