"""OCR 智能选择策略 - 自动选择最优 OCR 方式"""
import logging
from typing import Optional, Callable
from dataclasses import dataclass

from app.config import get_settings
from app.services.pdf_analyzer import PDFAnalysisResult
from app.services.cloud_ocr import (
    get_baidu_ocr,
    get_tencent_ocr,
    get_available_providers,
    OCRResult,
)

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class OCRSelection:
    """OCR 选择结果"""
    method: str           # "none", "local", "baidu", "tencent"
    reason: str
    can_fallback: bool    # 是否可以降级


def select_ocr_method(analysis: PDFAnalysisResult) -> OCRSelection:
    """
    根据 PDF 分析结果自动选择 OCR 方式

    Args:
        analysis: PDF 分析结果

    Returns:
        OCRSelection: 选择结果
    """
    # 无图片页面，不需要 OCR
    if analysis.image_pages == 0:
        return OCRSelection("none", "纯文本 PDF，无需 OCR", False)

    # 检查云端 OCR 是否可用
    available_providers = get_available_providers()

    # 本地处理条件：图片少 + 内存可控
    if analysis.image_pages <= settings.ocr_local_max_pages and analysis.estimated_memory_mb <= settings.ocr_local_max_memory_mb:
        return OCRSelection("local", f"图片页数较少({analysis.image_pages}页)，使用本地 OCR", False)

    # 内存超限，必须云端
    if analysis.estimated_memory_mb > settings.ocr_local_max_memory_mb:
        if available_providers:
            provider = available_providers[0]
            return OCRSelection(
                provider,
                f"预估内存 {analysis.estimated_memory_mb}MB 超出限制，使用云端 OCR",
                True
            )
        # 云端不可用，回退本地（带警告）
        logger.warning(f"内存超限但云端 OCR 未配置，强制使用本地 OCR: {analysis.estimated_memory_mb}MB")
        return OCRSelection("local", "云端 OCR 未配置，使用本地 OCR（可能内存不足）", False)

    # 图片页数多，优先云端
    if available_providers:
        provider = available_providers[0]
        return OCRSelection(
            provider,
            f"图片页数较多({analysis.image_pages}页)，使用云端 OCR 加速",
            True
        )

    # 云端不可用，使用本地
    return OCRSelection("local", f"云端 OCR 未配置，使用本地 OCR", False)


async def process_image_with_fallback(
    image_bytes: bytes,
    preferred_method: str,
    local_ocr_func: Callable[[bytes], str],
    progress_callback: Optional[Callable[[int, str], None]] = None
) -> tuple[str, str]:
    """
    带降级的图片 OCR 处理

    Args:
        image_bytes: 图片字节数据
        preferred_method: 首选方式 ("local", "baidu", "tencent")
        local_ocr_func: 本地 OCR 处理函数
        progress_callback: 进度回调

    Returns:
        tuple[recognized_text, actual_method]: 识别结果和实际使用的方式
    """
    if preferred_method == "local" or preferred_method == "none":
        return await local_ocr_func(image_bytes), "local"

    # 尝试云端 OCR
    provider = None
    if preferred_method == "baidu":
        provider = get_baidu_ocr()
    elif preferred_method == "tencent":
        provider = get_tencent_ocr()

    if provider and provider.is_configured():
        try:
            result = await provider.recognize(image_bytes)
            if result.success:
                return result.text, preferred_method
            logger.warning(f"云端 OCR 失败: {result.error}")
        except Exception as e:
            logger.warning(f"云端 OCR 调用异常: {e}")

    # 降级到本地 OCR
    if progress_callback:
        progress_callback(0, "云端 OCR 失败，自动切换本地 OCR...")
    logger.info("云端 OCR 失败，降级到本地 OCR")
    return await local_ocr_func(image_bytes), "local"
