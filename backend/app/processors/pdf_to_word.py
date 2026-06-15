import asyncio
import os
import gc
import tempfile
import logging
from typing import Callable, Optional
from pdf2docx import Converter
import fitz  # PyMuPDF
from docx import Document
from docx.shared import Inches
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)


def _get_ocr():
    """获取 OCR 实例"""
    try:
        from rapidocr_onnxruntime import RapidOCR
        return RapidOCR()
    except ImportError:
        return None


class PdfToWordProcessor(FileProcessor):
    async def process(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        enable_ocr: bool = False,
        ocr_method: str = "local",
        **kwargs
    ) -> str:
        loop = asyncio.get_running_loop()

        if enable_ocr:
            # 需要OCR的PDF（扫描件），使用手动OCR处理以获得更好的结果
            await loop.run_in_executor(
                None,
                self._convert_with_ocr,
                input_path,
                output_path,
                progress_callback
            )
        else:
            # 普通PDF，使用pdf2docx处理（保持布局和表格）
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
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ):
        """使用 pdf2docx 转换（保持布局和表格）"""
        report = self._make_report(progress_callback)

        report(10, "开始解析PDF...")

        cv = Converter(input_path)
        report(20, "转换中...")

        try:
            # 使用默认参数，pdf2docx会自动识别表格和布局
            cv.convert(output_path)
        finally:
            cv.close()
            # 释放内存
            del cv
            gc.collect()

        report(100, "转换完成")

    def _convert_with_ocr(
        self,
        input_path: str,
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ):
        """对扫描件PDF使用OCR，同时保留原图"""
        report = self._make_report(progress_callback)

        report(5, "初始化 OCR 引擎...")
        ocr = _get_ocr()
        if not ocr:
            report(0, "OCR 不可用，尝试普通转换...")
            self._convert(input_path, output_path, progress_callback)
            return

        report(10, "分析PDF结构...")
        doc = Document()
        pdf = fitz.open(input_path)
        total_pages = len(pdf)
        temp_files = []

        # 设置文档默认字体
        style = doc.styles['Normal']
        style.font.name = '宋体'

        try:
            for page_num in range(total_pages):
                progress = 10 + int((page_num / total_pages) * 80)
                report(progress, f"处理第 {page_num + 1}/{total_pages} 页...")

                page = pdf[page_num]
                text = page.get_text()

                if text.strip():
                    # 有文本内容，先尝试pdf2docx处理这一页
                    # 但由于我们在这里手动处理，直接添加文本
                    for line in text.split('\n'):
                        if line.strip():
                            doc.add_paragraph(line.strip())
                else:
                    # 图片页面：OCR识别 + 保留原图
                    pix = page.get_pixmap(dpi=150)
                    img_data = pix.tobytes("png")

                    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                        tmp.write(img_data)
                        tmp_path = tmp.name
                        temp_files.append(tmp_path)

                    # 先插入原图（保留原始布局）
                    doc.add_picture(tmp_path, width=Inches(6))

                    # 然后添加OCR识别的文字（方便编辑）
                    result, _ = ocr(tmp_path)
                    if result:
                        doc.add_paragraph()  # 空行分隔
                        ocr_para = doc.add_paragraph()
                        ocr_run = ocr_para.add_run("[OCR识别文字]")
                        ocr_run.font.name = '宋体'
                        ocr_run.italic = True

                        for line in result:
                            if not isinstance(line, (list, tuple)) or len(line) < 2:
                                continue
                            if isinstance(line[1], (list, tuple)) and len(line[1]) >= 1:
                                text_content = str(line[1][0])
                            else:
                                text_content = str(line[1])
                            if text_content.strip():
                                    para = doc.add_paragraph()
                                    run = para.add_run(text_content.strip())
                                    run.font.name = '宋体'

                if page_num < total_pages - 1:
                    doc.add_page_break()

            report(95, "保存文档...")
            doc.save(output_path)
            report(100, "转换完成")

        finally:
            try:
                pdf.close()
            except Exception:
                pass
            for tf in temp_files:
                try:
                    if os.path.exists(tf):
                        os.unlink(tf)
                except Exception as e:
                    logger.warning(f"清理临时文件失败: {e}")
            # 释放 OCR 内存
            del ocr
            gc.collect()
