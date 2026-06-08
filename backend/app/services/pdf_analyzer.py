"""PDF 分析服务 - 快速分析 PDF 结构，统计图片页面"""
import fitz  # PyMuPDF
from dataclasses import dataclass
from typing import Optional
from app.config import get_settings

settings = get_settings()


@dataclass
class PDFAnalysisResult:
    """PDF 分析结果"""
    total_pages: int
    image_pages: int          # 无文字的页面数
    text_pages: int           # 有文字的页面数
    estimated_memory_mb: int  # 预估内存使用
    estimated_local_time_sec: int  # 预估本地 OCR 时间
    estimated_cloud_time_sec: int  # 预估云端 OCR 时间


def analyze_pdf(pdf_path: str) -> PDFAnalysisResult:
    """
    快速分析 PDF，统计图片页面数量

    Args:
        pdf_path: PDF 文件路径

    Returns:
        PDFAnalysisResult: 分析结果
    """
    image_pages = 0
    total_memory = 0

    with fitz.open(pdf_path) as doc:
        total_pages = len(doc)

        for page in doc:
            text = page.get_text()
            if not text.strip():
                image_pages += 1
                # 预估内存: 页面尺寸 * 150DPI * 4字节(RGBA) * 开销系数
                rect = page.rect
                # DPI = 150, 1 point = 1/72 inch
                scale = 150 / 72
                pixels = rect.width * scale * rect.height * scale
                # 每像素 4 字节 (RGBA)，加上 1.2 倍处理开销
                total_memory += int(pixels * 4 / 1024 / 1024 * 1.2)

    text_pages = total_pages - image_pages

    # 预估时间
    estimated_local_time = int(image_pages * settings.ocr_local_time_per_page + 3)  # +3s 启动时间
    estimated_cloud_time = int(image_pages * settings.ocr_cloud_time_per_page + 2)  # +2s 网络延迟

    return PDFAnalysisResult(
        total_pages=total_pages,
        image_pages=image_pages,
        text_pages=text_pages,
        estimated_memory_mb=total_memory,
        estimated_local_time_sec=estimated_local_time,
        estimated_cloud_time_sec=estimated_cloud_time,
    )
