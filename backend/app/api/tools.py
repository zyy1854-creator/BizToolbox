import os
import re
import uuid
import json
import time
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import FileResponse, StreamingResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.database import async_session, get_db
from app.models.user import User
from app.models.ocr_usage import OCRUsage
from app.models.download_log import DownloadLog
from app.utils.dependencies import get_current_user
from app.utils.security import sanitize_filename
from app.processors.pdf_to_word import PdfToWordProcessor
from app.processors.word_to_pdf import WordToPdfProcessor
from app.processors.image_to_pdf import ImageToPdfProcessor
from app.processors.excel_merge import ExcelMergeProcessor
from app.processors.excel_split import ExcelSplitProcessor
from app.processors.excel_convert import ExcelConvertProcessor
from app.processors.pdf_split import PdfSplitProcessor
from app.processors.pdf_merge import PdfMergeProcessor
from app.processors.pdf_compress import PdfCompressProcessor
from app.services.task_manager import task_manager, TaskStatus
from app.services.pdf_analyzer import analyze_pdf, PDFAnalysisResult
from app.services.ocr_selector import select_ocr_method, OCRSelection
from app.services.cloud_ocr import get_available_providers
from app.services.download_service import create_download_token, get_download_info, create_sse_token, verify_sse_token

logger = logging.getLogger(__name__)

settings = get_settings()
router = APIRouter(prefix="/api/tools", tags=["tools"])

# 后台任务引用集合，防止 GC 回收
_background_tasks: set = set()

# 分块大小：1MB
CHUNK_SIZE = 1024 * 1024
# 图片转PDF总大小限制：100MB
MAX_IMAGE_TOTAL_SIZE = 100 * 1024 * 1024


async def save_upload_chunked(upload_file: UploadFile, dest_path: str, max_size: int | None = None) -> int:
    """分块保存上传文件，避免大文件占用过多内存"""
    if max_size is None:
        max_size = settings.max_upload_size_mb * 1024 * 1024

    total_size = 0
    try:
        with open(dest_path, "wb") as f:
            while True:
                chunk = await upload_file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > max_size:
                    limit_mb = max_size // (1024 * 1024)
                    raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({limit_mb}MB)")
                f.write(chunk)
    except HTTPException:
        if os.path.exists(dest_path):
            os.remove(dest_path)
        raise

    await upload_file.seek(0)
    return total_size


PROCESSORS = {
    "pdf-to-word": PdfToWordProcessor(),
    "word-to-pdf": WordToPdfProcessor(),
    "image-to-pdf": ImageToPdfProcessor(),
    "excel-merge": ExcelMergeProcessor(),
    "excel-split": ExcelSplitProcessor(),
    "excel-convert": ExcelConvertProcessor(),
    "pdf-split": PdfSplitProcessor(),
    "pdf-merge": PdfMergeProcessor(),
    "pdf-compress": PdfCompressProcessor(),
}

OUTPUT_EXT = {
    "pdf-to-word": ".docx",
    "word-to-pdf": ".pdf",
    "image-to-pdf": ".pdf",
    "excel-merge": ".xlsx",
    "excel-split": ".zip",
    "excel-convert": ".zip",
    "pdf-split": ".zip",
    "pdf-merge": ".pdf",
    "pdf-compress": ".pdf",
}


async def get_ocr_quota() -> dict[str, int]:
    """获取云端 OCR 剩余额度"""
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    available_providers = get_available_providers()

    quota = {}
    async with async_session() as session:
        for provider in available_providers:
            result = await session.execute(
                select(OCRUsage.count).where(
                    OCRUsage.provider == provider,
                    OCRUsage.month == current_month
                )
            )
            used = result.scalar() or 0
            quota[provider] = max(0, settings.ocr_monthly_quota - used)

    return quota


async def record_ocr_usage(provider: str, count: int = 1):
    """记录云端 OCR 使用次数（使用 SQL 原子更新避免竞态条件）"""
    from sqlalchemy import insert, update
    from sqlalchemy.dialects.postgresql import insert as pg_insert

    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    async with async_session() as session:
        # 使用 upsert 实现原子更新
        stmt = pg_insert(OCRUsage).values(
            provider=provider,
            month=current_month,
            count=count
        ).on_conflict_do_update(
            constraint="uq_ocr_usage_provider_month",
            set_={
                "count": OCRUsage.count + count,
                "updated_at": datetime.now(timezone.utc)
            }
        )
        await session.execute(stmt)
        await session.commit()


async def _run_conversion(task_id: str, processor_name: str, input_path: str, output_path: str, **kwargs):
    """后台执行转换任务（带并发控制）"""
    await task_manager.acquire_slot()
    try:
        processor = PROCESSORS[processor_name]

        def progress_callback(progress: int, message: str = ""):
            task_manager.update_progress(task_id, progress, message)

        task_manager.update_progress(task_id, 5, "开始处理...")

        if processor_name == "pdf-to-word":
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "image-to-pdf":
            # 图片转PDF支持多文件
            input_paths = kwargs.get("input_paths", [input_path])
            await processor.process(input_paths, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "excel-merge":
            # Excel 合并支持多文件
            input_paths = kwargs.get("input_paths", [input_path])
            logger.info(f"Excel merge: {len(input_paths)} files, mode={kwargs.get('merge_mode')}")
            await processor.process(input_paths, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "excel-split":
            # Excel 拆分
            logger.info(f"Excel split: mode={kwargs.get('split_mode')}, param={kwargs.get('split_param')}")
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "excel-convert":
            # Excel 格式转换
            input_paths = kwargs.get("input_paths", [input_path])
            logger.info(f"Excel convert: {len(input_paths)} files, mode={kwargs.get('convert_mode')}")
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "pdf-split":
            logger.info(f"PDF split: mode={kwargs.get('split_mode')}, param={kwargs.get('split_param')}")
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "pdf-merge":
            input_paths = kwargs.get("input_paths", [input_path])
            logger.info(f"PDF merge: {len(input_paths)} files")
            await processor.process(input_paths, output_path, progress_callback=progress_callback, **kwargs)
        elif processor_name == "pdf-compress":
            logger.info(f"PDF compress: quality={kwargs.get('quality')}")
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)
        else:
            await processor.process(input_path, output_path, progress_callback=progress_callback, **kwargs)

        task_manager.update_progress(task_id, 100, "转换完成")
        task_manager.complete_task(task_id, True)

        # 文件清理用独立 try/except，失败只记日志不影响任务状态
        try:
            if os.path.exists(input_path):
                os.remove(input_path)
            for ip in kwargs.get("input_paths", []):
                if os.path.exists(ip):
                    os.remove(ip)
        except Exception as cleanup_error:
            logger.warning(f"清理临时文件失败: {cleanup_error}")

    except Exception as e:
        logger.error(f"Task {task_id} failed: {str(e)}", exc_info=True)
        task_manager.complete_task(task_id, False, "文件处理失败，请检查文件是否正常")
        # 清理输入文件（用 try/except 保护，避免覆盖原始异常）
        try:
            if os.path.exists(input_path):
                os.remove(input_path)
            for ip in kwargs.get("input_paths", []):
                if os.path.exists(ip):
                    os.remove(ip)
        except Exception as cleanup_error:
            logger.warning(f"清理临时文件失败: {cleanup_error}")
        # 清理可能已部分写入的输出文件
        if output_path and os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception as cleanup_err:
                logger.warning(f"Failed to cleanup output file: {cleanup_err}")
    finally:
        task_manager.release_slot()


async def _record_tool_usage(user_id: int, tool_type: str):
    """异步记录工具使用日志（fire-and-forget）"""
    try:
        async with async_session() as session:
            session.add(DownloadLog(
                user_id=user_id,
                resource_type=f"tool_conversion:{tool_type}",
                resource_id=0,
            ))
            await session.commit()
    except Exception as e:
        logger.warning(f"记录工具使用日志失败: {e}")


@router.post("/convert")
async def create_conversion_task(
    file: UploadFile = File(default=None),
    files: list[UploadFile] = File(default=None),
    type: str = Form(...),
    enable_ocr: bool = Form(False),
    merge_mode: str = Form(default="multi-sheet"),
    keep_headers: str = Form(default="first"),
    split_mode: str = Form(default="by-sheet"),
    split_param: str = Form(default=None),
    convert_mode: str = Form(default="xls-to-xlsx"),
    output_name: str = Form(default=None),
    images_per_page: int = Form(default=1),
    quality: str = Form(default="medium"),
    compress_images: bool = Form(default=True),
    remove_metadata: bool = Form(default=True),
    current_user: User = Depends(get_current_user),
):
    """创建转换任务"""
    logger.info(f"收到转换请求: type={type}, images_per_page={images_per_page}")
    if type not in PROCESSORS:
        raise HTTPException(status_code=400, detail=f"不支持的转换类型: {type}")

    # 检查并发限制
    if not task_manager.can_accept_task:
        raise HTTPException(
            status_code=429,
            detail=f"服务器繁忙，当前有 {task_manager.active_count} 个任务正在处理，请稍后重试"
        )

    allowed_extensions = {
        "pdf-to-word": [".pdf"],
        "word-to-pdf": [".docx", ".doc"],
        "image-to-pdf": [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"],
        "excel-merge": [".xlsx", ".xls"],
        "excel-split": [".xlsx", ".xls"],
        "excel-convert": [".xlsx", ".xls"],
        "pdf-split": [".pdf"],
        "pdf-merge": [".pdf"],
        "pdf-compress": [".pdf"],
    }

    temp_dir = os.path.join(settings.upload_dir, "temp")
    os.makedirs(temp_dir, exist_ok=True)

    uid = uuid.uuid4().hex
    kwargs = {}
    ocr_selection = None

    # 图片转PDF支持多文件
    if type == "image-to-pdf":
        if not files:
            raise HTTPException(status_code=400, detail="请选择图片文件")

        if len(files) > 20:
            raise HTTPException(status_code=400, detail="最多支持20张图片")

        input_paths = []
        safe_filename = "images"
        total_upload_size = 0

        for i, f in enumerate(files):
            ext = os.path.splitext(f.filename or "")[1].lower()
            if ext not in allowed_extensions[type]:
                raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

            safe_name = sanitize_filename(f.filename) or f"image_{i}"
            input_path = os.path.join(temp_dir, f"{uid}_{i}_{safe_name}")
            file_size = await save_upload_chunked(f, input_path)
            total_upload_size += file_size
            if total_upload_size > MAX_IMAGE_TOTAL_SIZE:
                # 清理已上传的文件
                for path in input_paths:
                    if os.path.exists(path):
                        os.remove(path)
                if os.path.exists(input_path):
                    os.remove(input_path)
                raise HTTPException(
                    status_code=400,
                    detail=f"总文件大小超过限制（最大 {MAX_IMAGE_TOTAL_SIZE // 1024 // 1024}MB）"
                )
            input_paths.append(input_path)

            if i == 0:
                safe_filename = safe_name

        kwargs["input_paths"] = input_paths
        kwargs["images_per_page"] = images_per_page
        if output_name:
            kwargs["output_name"] = output_name
        input_path = input_paths[0]  # 用于兼容
        output_path = os.path.join(temp_dir, f"{uid}_output.pdf")

    # Excel 合并支持多文件
    elif type == "excel-merge":
        # 根据合并模式决定文件数量
        if merge_mode == "sheets-to-one":
            # 单文件多工作表合并，只需要一个文件
            if not file:
                raise HTTPException(status_code=400, detail="请选择文件")

            ext = os.path.splitext(file.filename or "")[1].lower()
            if ext not in allowed_extensions[type]:
                raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

            safe_filename = sanitize_filename(file.filename) or "unknown"
            input_path = os.path.join(temp_dir, f"{uid}_{safe_filename}")
            output_path = os.path.join(temp_dir, f"{uid}_output.xlsx")

            await save_upload_chunked(file, input_path)

        else:
            # 多文件合并，需要多个文件
            if not files or len(files) < 2:
                raise HTTPException(status_code=400, detail="请选择至少2个文件进行合并")

            if len(files) > 20:
                raise HTTPException(status_code=400, detail="最多支持20个文件")

            input_paths = []
            safe_filename = "merged"

            for i, f in enumerate(files):
                ext = os.path.splitext(f.filename or "")[1].lower()
                if ext not in allowed_extensions[type]:
                    raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

                safe_name = sanitize_filename(f.filename) or f"excel_{i}"
                file_path = os.path.join(temp_dir, f"{uid}_{i}_{safe_name}")
                await save_upload_chunked(f, file_path)
                input_paths.append(file_path)

            kwargs["input_paths"] = input_paths
            input_path = input_paths[0]  # 用于兼容
            output_path = os.path.join(temp_dir, f"{uid}_output.xlsx")

        # 添加合并参数
        kwargs["merge_mode"] = merge_mode
        kwargs["keep_headers"] = keep_headers
        if output_name:
            kwargs["output_name"] = output_name

    # Excel 拆分处理
    elif type == "excel-split":
        if not file:
            raise HTTPException(status_code=400, detail="请选择文件")

        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in allowed_extensions[type]:
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

        safe_filename = sanitize_filename(file.filename or "unknown")
        input_path = os.path.join(temp_dir, f"{uid}_{safe_filename}")
        output_path = os.path.join(temp_dir, f"{uid}_output.zip")

        await save_upload_chunked(file, input_path)

        # 添加拆分参数
        kwargs["split_mode"] = split_mode
        if split_param:
            # 按行数拆分时，转换为整数
            if split_mode == "by-rows":
                try:
                    kwargs["split_param"] = int(split_param)
                except ValueError:
                    raise HTTPException(status_code=400, detail="行数参数必须是整数")
            else:
                kwargs["split_param"] = split_param
        if output_name:
            kwargs["output_name"] = output_name

    # Excel 格式转换处理
    elif type == "excel-convert":
        if not files or len(files) < 1:
            raise HTTPException(status_code=400, detail="请选择文件")

        if len(files) > 20:
            raise HTTPException(status_code=400, detail="最多支持20个文件")

        input_paths = []
        safe_filename = "converted"

        # 根据转换模式筛选文件
        source_ext = '.xls' if convert_mode == 'xls-to-xlsx' else '.xlsx'

        for i, f in enumerate(files):
            ext = os.path.splitext(f.filename or "")[1].lower()
            if ext not in allowed_extensions[type]:
                raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

            # 检查文件扩展名是否匹配转换模式
            if ext != source_ext:
                raise HTTPException(
                    status_code=400,
                    detail=f"转换模式为 {convert_mode}，但文件 {f.filename} 扩展名是 {ext}"
                )

            safe_name = sanitize_filename(f.filename or f"excel_{i}")
            file_path = os.path.join(temp_dir, f"{uid}_{i}_{safe_name}")
            await save_upload_chunked(f, file_path)
            input_paths.append(file_path)

        kwargs["input_paths"] = input_paths
        kwargs["convert_mode"] = convert_mode
        input_path = input_paths[0]  # 用于兼容
        output_path = os.path.join(temp_dir, f"{uid}_output.zip")
        if output_name:
            kwargs["output_name"] = output_name

    # PDF 拆分处理
    elif type == "pdf-split":
        if not file:
            raise HTTPException(status_code=400, detail="请选择文件")

        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in allowed_extensions[type]:
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

        safe_filename = sanitize_filename(file.filename) or "unknown"
        input_path = os.path.join(temp_dir, f"{uid}_{safe_filename}")
        output_path = os.path.join(temp_dir, f"{uid}_output.zip")

        await save_upload_chunked(file, input_path)

        kwargs["split_mode"] = split_mode
        if split_mode == "by-pages":
            try:
                kwargs["split_param"] = int(split_param) if split_param else 1
            except ValueError:
                raise HTTPException(status_code=400, detail="页数参数必须是整数")
        else:
            kwargs["split_param"] = split_param
        if output_name:
            kwargs["output_name"] = output_name

    # PDF 合并处理
    elif type == "pdf-merge":
        if not files or len(files) < 2:
            raise HTTPException(status_code=400, detail="请选择至少2个文件进行合并")

        if len(files) > 20:
            raise HTTPException(status_code=400, detail="最多支持20个文件")

        input_paths = []
        safe_filename = "merged"

        for i, f in enumerate(files):
            ext = os.path.splitext(f.filename or "")[1].lower()
            if ext not in allowed_extensions[type]:
                raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

            safe_name = sanitize_filename(f.filename) or f"pdf_{i}"
            file_path = os.path.join(temp_dir, f"{uid}_{i}_{safe_name}")
            await save_upload_chunked(f, file_path)
            input_paths.append(file_path)

        kwargs["input_paths"] = input_paths
        input_path = input_paths[0]
        output_path = os.path.join(temp_dir, f"{uid}_output.pdf")

    # PDF 压缩处理
    elif type == "pdf-compress":
        if not file:
            raise HTTPException(status_code=400, detail="请选择文件")

        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in allowed_extensions[type]:
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

        safe_filename = sanitize_filename(file.filename) or "unknown"
        input_path = os.path.join(temp_dir, f"{uid}_{safe_filename}")
        output_path = os.path.join(temp_dir, f"{uid}_output.pdf")

        await save_upload_chunked(file, input_path)

        kwargs["quality"] = quality
        kwargs["compress_images"] = compress_images
        kwargs["remove_metadata"] = remove_metadata

    else:
        # 单文件处理
        if not file:
            raise HTTPException(status_code=400, detail="请选择文件")

        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in allowed_extensions[type]:
            raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

        safe_filename = sanitize_filename(file.filename or "unknown")
        input_path = os.path.join(temp_dir, f"{uid}_{safe_filename}")
        output_path = os.path.join(temp_dir, f"{uid}_output{OUTPUT_EXT[type]}")

        await save_upload_chunked(file, input_path)

        if output_name:
            kwargs["output_name"] = output_name

    # PDF 转 Word 且启用 OCR 时，自动选择 OCR 方式
    if type == "pdf-to-word" and enable_ocr:
        try:
            analysis = analyze_pdf(input_path)
            quota = await get_ocr_quota()
            ocr_selection = select_ocr_method(analysis)

            kwargs["enable_ocr"] = True
            kwargs["ocr_method"] = ocr_selection.method

            logger.info(f"OCR 自动选择: {ocr_selection.method}, 原因: {ocr_selection.reason}")

        except Exception as e:
            logger.error(f"PDF 分析失败: {e}")
            kwargs["enable_ocr"] = True
            kwargs["ocr_method"] = "local"  # 默认使用本地

    elif type == "pdf-to-word":
        kwargs["enable_ocr"] = False

    # 对于支持自定义文件名的类型，使用用户指定的输出文件名
    if type in ["excel-merge", "excel-split", "excel-convert", "pdf-split", "pdf-merge", "pdf-to-word", "word-to-pdf", "image-to-pdf"] and output_name:
        task = task_manager.create_task(type, input_path, output_path, original_filename=output_name, user_id=current_user.id, **kwargs)
    else:
        task = task_manager.create_task(type, input_path, output_path, original_filename=safe_filename, user_id=current_user.id, **kwargs)

    # 如果有 OCR 选择信息，添加到任务元数据
    if ocr_selection:
        task_manager.update_progress(task.id, 0, ocr_selection.reason)

    # 创建 SSE token（避免 JWT 通过 URL 传递）
    sse_token = create_sse_token(current_user.id, task.id)

    # 启动后台任务（保存引用防止 GC 回收）
    bg_task = asyncio.create_task(_run_conversion(task.id, type, input_path, output_path, **kwargs))
    _background_tasks.add(bg_task)
    bg_task.add_done_callback(_background_tasks.discard)

    # 记录工具使用日志（fire-and-forget，不影响主流程）
    asyncio.create_task(_record_tool_usage(current_user.id, type))

    return {
        "task_id": task.id,
        "sse_token": sse_token,
        "message": "任务已创建",
        "ocr_method": ocr_selection.method if ocr_selection else None,
        "ocr_reason": ocr_selection.reason if ocr_selection else None,
    }


@router.get("/tasks/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: User = Depends(get_current_user),
):
    """查询任务状态"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 验证任务所有权
    if task.user_id is not None and task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "id": task.id,
        "status": task.status.value,
        "progress": task.progress,
        "message": task.message,
        "error": task.error,
    }


@router.get("/tasks/{task_id}/progress")
async def get_task_progress_stream(
    task_id: str,
    token: str | None = None,
):
    """SSE进度流（使用专用 SSE token 认证）"""
    # 验证 SSE token
    if not token:
        raise HTTPException(status_code=401, detail="缺少认证令牌")

    user_id = verify_sse_token(token, task_id)
    if not user_id:
        raise HTTPException(status_code=401, detail="无效或过期的认证令牌")

    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    async def event_generator():
        start_time = time.time()
        max_duration = 3600  # 1小时超时
        last_progress = -1
        last_heartbeat = time.time()  # 心跳计时器

        while True:
            # 超时检查
            if time.time() - start_time > max_duration:
                yield f"data: {json.dumps({'error': '连接超时', 'status': 'timeout'})}\n\n"
                break

            task = task_manager.get_task(task_id)
            if not task:
                yield f"data: {json.dumps({'error': '任务不存在'})}\n\n"
                break

            if task.progress != last_progress:
                data = {
                    "progress": task.progress,
                    "message": task.message,
                    "status": task.status.value,
                }
                yield f"data: {json.dumps(data)}\n\n"
                last_progress = task.progress
                last_heartbeat = time.time()  # 有数据发送时重置心跳计时
            elif time.time() - last_heartbeat > 15:
                # SSE 心跳注释，防止 Nginx 等反向代理因空闲超时断开连接
                yield ": heartbeat\n\n"
                last_heartbeat = time.time()

            if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                # 确保终态事件一定发送（避免 progress 未变化时跳过 yield）
                if task.progress == last_progress:
                    data = {
                        "progress": task.progress,
                        "message": task.message,
                        "status": task.status.value,
                        "error": task.error,
                    }
                    yield f"data: {json.dumps(data)}\n\n"
                break

            await asyncio.sleep(0.3)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/tasks/{task_id}/download")
async def download_result(
    task_id: str,
    current_user: User = Depends(get_current_user),
):
    """下载转换结果（返回临时下载链接）"""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 验证任务所有权
    if task.user_id is not None and task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="任务未完成")

    if not os.path.exists(task.output_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    # 使用原始文件名（去除原扩展名，添加新扩展名）
    if task.original_filename:
        base_name = os.path.splitext(task.original_filename)[0]
        filename = f"{base_name}{OUTPUT_EXT[task.processor_name]}"
    else:
        filename = f"converted{OUTPUT_EXT[task.processor_name]}"
    token = create_download_token(task.output_path, filename, current_user.id)

    return {"download_url": f"/api/tools/download/{token}"}


@router.get("/download/{token}")
async def download_file(token: str):
    """通用文件下载（无需认证，使用临时 token）"""
    info = get_download_info(token)
    if not info:
        raise HTTPException(status_code=403, detail="下载链接已过期或无效")

    if not os.path.exists(info["file_path"]):
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        info["file_path"],
        filename=info["filename"],
        media_type="application/octet-stream"
    )


@router.post("/excel/columns")
async def get_excel_columns(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """获取 Excel 文件的列名列表"""
    import tempfile
    from app.utils.excel_loader import load_workbook_with_fallback

    # 检查文件格式
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in [".xlsx", ".xls"]:
        raise HTTPException(status_code=400, detail="只支持 .xlsx 和 .xls 格式")

    # 使用 NamedTemporaryFile 替代不安全的 mktemp
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp_path = tmp.name
    await save_upload_chunked(file, tmp_path)

    try:
        # 使用公共模块读取，支持 .xls 格式
        try:
            wb = load_workbook_with_fallback(tmp_path)
        except Exception as e:
            logger.warning(f"Excel 列读取失败: {str(e)}", exc_info=True)
            raise HTTPException(status_code=400, detail="无法读取文件，请检查文件格式是否正确")

        try:
            ws = wb.active

            # 获取第一行作为列名
            columns = []
            for cell in ws[1]:
                if cell.value:
                    columns.append(str(cell.value))
                else:
                    columns.append(f"列{cell.column}")

            return {"columns": columns}
        finally:
            wb.close()
    finally:
        # 清理临时文件
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.post("/pdf/info")
async def get_pdf_info(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """获取 PDF 文件信息（页数等）"""
    import tempfile
    import fitz

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext != ".pdf":
        raise HTTPException(status_code=400, detail="只支持 .pdf 格式")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name

    total_size = await save_upload_chunked(file, tmp_path)

    # 文件大小限制 (50MB)
    max_size = 50 * 1024 * 1024
    if total_size > max_size:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({max_size // (1024*1024)}MB)")

    try:
        with fitz.open(tmp_path) as doc:
            info = {
                "pages": len(doc),
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "file_size": total_size,
            }
        return info
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.get("/list")
async def list_tools(response: Response):
    """返回可用工具列表（缓存 1 小时）"""
    response.headers["Cache-Control"] = "public, max-age=3600"
    return [
        {"id": "password-generator", "name": "密码生成器", "category": "文本工具", "type": "frontend", "icon": "Lock"},
        {"id": "json-formatter", "name": "JSON格式化", "category": "文本工具", "type": "frontend", "icon": "Operation"},
        {"id": "base64", "name": "Base64编解码", "category": "编码工具", "type": "frontend", "icon": "Switch"},
        {"id": "url-codec", "name": "URL编解码", "category": "编码工具", "type": "frontend", "icon": "Link"},
        {"id": "timestamp", "name": "时间戳转换", "category": "时间工具", "type": "frontend", "icon": "Timer"},
        {"id": "regex", "name": "正则测试", "category": "开发工具", "type": "frontend", "icon": "Search"},
        {"id": "pdf-to-word", "name": "PDF转Word", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "word-to-pdf", "name": "Word转PDF", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "image-to-pdf", "name": "图片转PDF", "category": "文件转换", "type": "backend", "icon": "Picture"},
        {"id": "excel-merge", "name": "Excel合并", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "excel-split", "name": "Excel拆分", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "excel-convert", "name": "Excel格式转换", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "pdf-split", "name": "PDF拆分", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "pdf-merge", "name": "PDF合并", "category": "文件转换", "type": "backend", "icon": "Document"},
        {"id": "pdf-compress", "name": "PDF压缩", "category": "文件转换", "type": "backend", "icon": "Document"},
    ]


@router.post("/usage")
async def report_tool_usage(
    tool_id: str = Query(..., description="工具标识，如 password-generator"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """记录前端工具使用（5分钟防抖：同一用户同一工具5分钟内不重复计数）"""
    # 校验 tool_id 为已知的前端工具标识，防止注入
    ALLOWED_TOOL_IDS = {
        "password-generator", "json-formatter", "base64",
        "url-codec", "timestamp", "regex",
    }
    if tool_id not in ALLOWED_TOOL_IDS:
        raise HTTPException(status_code=400, detail=f"未知工具标识: {tool_id}")

    # 检查 5 分钟内是否已记录
    five_min_ago = datetime.now(timezone.utc) - timedelta(minutes=5)
    result = await db.execute(
        select(DownloadLog).where(
            DownloadLog.user_id == current_user.id,
            DownloadLog.resource_type == f"tool_frontend:{tool_id}",
            DownloadLog.downloaded_at > five_min_ago,
        )
    )
    if result.scalar_one_or_none():
        return {"recorded": False, "message": "已记录过"}

    db.add(DownloadLog(
        user_id=current_user.id,
        resource_type=f"tool_frontend:{tool_id}",
        resource_id=0,
    ))
    await db.commit()
    return {"recorded": True}
