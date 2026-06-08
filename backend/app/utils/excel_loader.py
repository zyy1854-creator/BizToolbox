"""Excel 文件加载工具模块"""
import os
import logging
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font
import xlrd

logger = logging.getLogger(__name__)


def load_workbook_with_fallback(file_path: str) -> Workbook:
    """加载工作簿，支持 .xlsx 和 .xls 格式

    Args:
        file_path: Excel 文件路径

    Returns:
        openpyxl Workbook 对象

    Raises:
        RuntimeError: 文件无法读取或格式不支持
    """
    ext = os.path.splitext(file_path)[1].lower()

    # 方法1: 尝试使用 openpyxl 直接读取（支持真正的 .xlsx 文件）
    try:
        return load_workbook(file_path, data_only=False)
    except Exception as e:
        logger.warning(f"openpyxl 直接读取失败 {file_path}: {e}")

    # 方法2: 对于 .xls 扩展名的文件，尝试 xlrd 读取旧格式
    if ext == '.xls':
        try:
            return convert_xls_to_xlsx(file_path)
        except Exception as e2:
            error_msg = str(e2)
            # 检查是否是"实际是 xlsx 格式"的错误
            if 'xlsx file' in error_msg.lower():
                # 文件扩展名是 .xls 但实际是 .xlsx 格式，用 openpyxl 重试
                logger.info(f"文件扩展名是 .xls 但实际是 .xlsx 格式，尝试用 openpyxl 读取")
                try:
                    return load_workbook(file_path, data_only=False)
                except Exception as e3:
                    logger.error(f"openpyxl 重试也失败: {e3}")
            # 其他错误或重试失败
            raise RuntimeError(
                f"文件 '{os.path.basename(file_path)}' 无法读取。\n"
                f"该文件扩展名是 .xls，但读取失败。\n"
                f"错误详情: {error_msg}\n"
                f"建议：将文件另存为 .xlsx 格式后重试"
            )

    # 方法3: 文件格式无法识别
    raise RuntimeError(
        f"文件 '{os.path.basename(file_path)}' 无法读取。\n"
        f"该文件扩展名是 {ext}，但 openpyxl 无法识别。\n"
        f"请确认文件格式正确：\n"
        f"  - 如果是 .xls 格式，请另存为 .xlsx 后重试\n"
        f"  - 如果是 .xlsx 格式，请检查文件是否损坏"
    )


def convert_xls_to_xlsx(xls_path: str) -> Workbook:
    """将 .xls 文件转换为 openpyxl Workbook 对象

    Args:
        xls_path: .xls 文件路径

    Returns:
        openpyxl Workbook 对象
    """
    xls_book = xlrd.open_workbook(xls_path, formatting_info=True)
    new_wb = Workbook()
    # 移除默认创建的工作表
    if 'Sheet' in new_wb.sheetnames:
        del new_wb['Sheet']

    for sheet_index in range(xls_book.nsheets):
        xls_sheet = xls_book.sheet_by_index(sheet_index)
        ws = new_wb.create_sheet(title=xls_sheet.name)

        # 复制数据和基本格式
        for row_idx in range(xls_sheet.nrows):
            for col_idx in range(xls_sheet.ncols):
                cell = xls_sheet.cell(row_idx, col_idx)
                new_cell = ws.cell(row=row_idx + 1, column=col_idx + 1)

                # 设置值
                if cell.ctype == xlrd.XL_CELL_TEXT:
                    new_cell.value = cell.value
                elif cell.ctype == xlrd.XL_CELL_NUMBER:
                    new_cell.value = cell.value
                elif cell.ctype == xlrd.XL_CELL_DATE:
                    new_cell.value = xlrd.xldate_as_datetime(cell.value, xls_book.datemode)
                elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                    new_cell.value = bool(cell.value)
                elif cell.ctype == xlrd.XL_CELL_ERROR:
                    new_cell.value = xlrd.error_text_from_code[cell.value]
                # XL_CELL_BLANK 和 XL_CELL_EMPTY 不设置值

                # 复制格式（简化版本）
                xf = xls_book.xf_list[cell.xf_index]
                if xf:
                    # 设置字体
                    font = xls_book.font_list[xf.font_index]
                    if font:
                        new_cell.font = Font(
                            name=font.name,
                            size=font.height / 20,  # xlrd 使用 twips
                            bold=font.bold,
                            italic=font.italic,
                        )

    return new_wb
