import asyncio
import os
import logging
import tempfile
import shutil
from typing import Callable, Optional, Union, List
from PIL import Image
from PyPDF2 import PdfMerger
from app.processors.base import FileProcessor

logger = logging.getLogger(__name__)

# A4 尺寸（像素，150 DPI）- 适合高分辨率扫描图
A4_WIDTH = 1240   # 210mm * 150 / 25.4
A4_HEIGHT = 1754  # 297mm * 150 / 25.4
MARGIN = 40       # 页边距


class ImageToPdfProcessor(FileProcessor):
    async def process(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        **kwargs
    ) -> str:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            self._convert,
            input_path,
            output_path,
            progress_callback,
            kwargs.get("images_per_page", 1)
        )
        return output_path

    def _convert(
        self,
        input_path: Union[str, List[str]],
        output_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
        images_per_page: int = 1
    ):
        report = self._make_report(progress_callback)

        # 支持单文件或多文件
        if isinstance(input_path, str):
            input_paths = [input_path]
        else:
            input_paths = input_path

        # 调试日志
        logger.info(f"ImageToPdf: images_per_page={images_per_page}, total_images={len(input_paths)}")

        if not input_paths:
            raise RuntimeError("没有输入图片")

        total = len(input_paths)
        report(5, f"处理 {total} 张图片...")

        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        # 流式处理：每页一张图片时，逐张处理并合并临时 PDF
        if images_per_page == 1:
            self._convert_streaming(input_paths, output_path, total, report)
        else:
            # 多图合一页：使用批量处理但限制批次大小
            self._convert_batched(input_paths, output_path, total, images_per_page, report)

    def _convert_streaming(
        self,
        input_paths: List[str],
        output_path: str,
        total: int,
        report
    ):
        """流式处理：逐张加载图片，生成临时 PDF 后合并"""
        temp_pdfs = []
        try:
            for i, img_path in enumerate(input_paths):
                progress = 5 + int((i / total) * 80)
                report(progress, f"处理第 {i + 1}/{total} 张图片...")

                if not os.path.exists(img_path):
                    raise RuntimeError(f"输入文件不存在: {img_path}")

                # 加载单张图片
                img = Image.open(img_path)
                try:
                    # 转换颜色模式
                    img = self._ensure_rgb(img)

                    # 缩放以适应 A4
                    img_resized = self._resize_to_fit_a4(img)

                    # 创建单页临时 PDF
                    temp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                    temp_pdf.close()
                    img_resized.save(temp_pdf.name, "PDF", resolution=100.0)
                    temp_pdfs.append(temp_pdf.name)

                    # 立即释放内存
                    img_resized.close()
                finally:
                    img.close()  # 确保原图关闭

            report(90, "合并PDF...")

            # 合并所有临时 PDF
            if len(temp_pdfs) == 1:
                shutil.move(temp_pdfs[0], output_path)
            else:
                merger = PdfMerger()
                for temp_pdf in temp_pdfs:
                    merger.append(temp_pdf)
                merger.write(output_path)
                merger.close()

            # 验证输出
            self._validate_output(output_path)
            report(100, "转换完成")

        finally:
            # 清理临时文件
            for temp_pdf in temp_pdfs:
                try:
                    if os.path.exists(temp_pdf):
                        os.remove(temp_pdf)
                except Exception as e:
                    logger.warning(f"清理临时文件失败: {e}")

    def _convert_batched(
        self,
        input_paths: List[str],
        output_path: str,
        total: int,
        images_per_page: int,
        report
    ):
        """批量处理：分批加载图片，控制内存使用"""
        pages = []
        temp_images = []

        try:
            for i, img_path in enumerate(input_paths):
                progress = 5 + int((i / total) * 40)
                report(progress, f"加载第 {i + 1}/{total} 张图片...")

                if not os.path.exists(img_path):
                    raise RuntimeError(f"输入文件不存在: {img_path}")

                img = Image.open(img_path)
                img = self._ensure_rgb(img)
                temp_images.append(img)

            report(50, "生成PDF页面...")
            pages = self._create_pages(temp_images, images_per_page, report)

            report(90, "保存PDF...")
            if len(pages) == 1:
                pages[0].save(output_path, "PDF", resolution=100.0)
            else:
                pages[0].save(
                    output_path,
                    "PDF",
                    resolution=100.0,
                    save_all=True,
                    append_images=pages[1:]
                )

            self._validate_output(output_path)
            report(100, "转换完成")

        finally:
            # 关闭页面图片
            for page in pages:
                try:
                    page.close()
                except Exception as e:
                    logger.warning(f"关闭页面图片失败: {e}")
            # 关闭原始图片
            for img in temp_images:
                try:
                    img.close()
                except Exception as e:
                    logger.warning(f"关闭原始图片失败: {e}")

    def _ensure_rgb(self, img: Image.Image) -> Image.Image:
        """确保图片为 RGB 模式"""
        if img.mode in ("RGBA", "P", "LA", "PA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            if img.mode in ("RGBA", "LA", "PA"):
                background.paste(img, mask=img.split()[-1])
                img = background
            else:
                img = img.convert("RGB")
        elif img.mode != "RGB":
            img = img.convert("RGB")
        return img

    def _resize_to_fit_a4(self, img: Image.Image) -> Image.Image:
        """缩放图片以适应 A4，保持宽高比"""
        width, height = img.size
        ratio = min(A4_WIDTH / width, A4_HEIGHT / height)

        if ratio < 1:
            new_width = int(width * ratio)
            new_height = int(height * ratio)
            return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        return img.copy()

    def _validate_output(self, output_path: str):
        """验证输出文件"""
        if not os.path.exists(output_path):
            raise RuntimeError("PDF文件生成失败")
        if os.path.getsize(output_path) == 0:
            raise RuntimeError("生成的PDF文件为空")

    def _create_pages(self, images: List[Image.Image], images_per_page: int, report) -> List[Image.Image]:
        """根据布局创建 PDF 页面"""
        if images_per_page == 1:
            # 每页一张图片，直接返回原图
            return list(images)

        # 计算网格布局
        if images_per_page == 2:
            cols, rows = 1, 2
        elif images_per_page == 4:
            cols, rows = 2, 2
        elif images_per_page == 6:
            cols, rows = 2, 3
        else:
            cols, rows = 2, 2  # 默认 4 张

        # 计算每个单元格的大小
        cell_width = (A4_WIDTH - MARGIN * (cols + 1)) // cols
        cell_height = (A4_HEIGHT - MARGIN * (rows + 1)) // rows

        pages = []
        total = len(images)
        total_pages = (total + images_per_page - 1) // images_per_page

        for page_idx in range(total_pages):
            progress = 50 + int((page_idx / total_pages) * 40)
            report(progress, f"生成第 {page_idx + 1}/{total_pages} 页...")

            # 创建白色背景页面
            page = Image.new("RGB", (A4_WIDTH, A4_HEIGHT), (255, 255, 255))

            # 计算当前页面的图片范围
            start_idx = page_idx * images_per_page
            end_idx = min(start_idx + images_per_page, total)

            for i in range(start_idx, end_idx):
                img = images[i]
                pos = i - start_idx  # 当前页面内的位置

                # 计算行列
                row = pos // cols
                col = pos % cols

                # 计算位置
                x = MARGIN + col * (cell_width + MARGIN)
                y = MARGIN + row * (cell_height + MARGIN)

                # 缩放图片以适应单元格，保持宽高比
                img_resized = self._resize_to_fit(img, cell_width, cell_height)

                # 居中放置
                paste_x = x + (cell_width - img_resized.width) // 2
                paste_y = y + (cell_height - img_resized.height) // 2

                page.paste(img_resized, (paste_x, paste_y))

                # 关闭缩放后的临时图片
                try:
                    img_resized.close()
                except Exception as e:
                    logger.warning(f"关闭缩放图片失败: {e}")

            pages.append(page)

        return pages

    def _resize_to_fit(self, img: Image.Image, max_width: int, max_height: int) -> Image.Image:
        """缩放图片以适应指定大小，保持宽高比"""
        width, height = img.size

        # 计算缩放比例
        ratio = min(max_width / width, max_height / height)
        if ratio >= 1:
            # 图片已经足够小，直接返回
            return img.copy()

        new_width = int(width * ratio)
        new_height = int(height * ratio)

        return img.resize((new_width, new_height), Image.Resampling.LANCZOS)
