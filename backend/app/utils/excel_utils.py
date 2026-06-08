"""Excel 公共工具函数"""
from copy import copy
from openpyxl import Workbook


def copy_sheet(source_sheet, target_sheet):
    """复制整个工作表（包括数据和格式）"""
    # 复制列宽
    for col_idx, col_dim in source_sheet.column_dimensions.items():
        target_sheet.column_dimensions[col_idx].width = col_dim.width
        target_sheet.column_dimensions[col_idx].hidden = col_dim.hidden

    # 复制行高
    for row_idx, row_dim in source_sheet.row_dimensions.items():
        target_sheet.row_dimensions[row_idx].height = row_dim.height
        target_sheet.row_dimensions[row_idx].hidden = row_dim.hidden

    # 复制合并单元格
    for merged_range in source_sheet.merged_cells.ranges:
        target_sheet.merge_cells(str(merged_range))

    # 复制单元格
    for row in source_sheet.iter_rows():
        for cell in row:
            new_cell = target_sheet.cell(row=cell.row, column=cell.column)
            copy_cell(cell, new_cell)


def copy_cell(source_cell, target_cell):
    """复制单元格（包括值和格式）"""
    target_cell.value = source_cell.value

    if source_cell.has_style:
        target_cell.font = copy(source_cell.font)
        target_cell.border = copy(source_cell.border)
        target_cell.fill = copy(source_cell.fill)
        target_cell.number_format = source_cell.number_format
        target_cell.protection = copy(source_cell.protection)
        target_cell.alignment = copy(source_cell.alignment)

    # 复制数据验证（如果存在）
    if hasattr(source_cell, 'data_validation') and source_cell.data_validation:
        try:
            target_cell.data_validation = copy(source_cell.data_validation)
        except Exception:
            pass  # 忽略数据验证复制错误


def sanitize_filename(name: str, max_length: int = 50) -> str:
    """清理文件名，移除非法字符"""
    illegal_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    result = name
    for char in illegal_chars:
        result = result.replace(char, '_')
    return result[:max_length]


def ensure_unique_sheet_name(wb: Workbook, base_name: str) -> str:
    """确保工作表名称唯一且不超过 31 字符"""
    # Excel 工作表名称最大 31 字符
    name = base_name[:31]
    counter = 1

    while name in wb.sheetnames:
        suffix = f"_{counter}"
        name = base_name[:31 - len(suffix)] + suffix
        counter += 1

    return name
