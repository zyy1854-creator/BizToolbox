"""云端 OCR 服务 - 封装百度和腾讯云 OCR API"""
import base64
import hashlib
import hmac
import json
import time
import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import httpx
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# 共享的 HTTP 客户端实例
_http_client: Optional[httpx.AsyncClient] = None
_client_lock = asyncio.Lock()


async def get_http_client() -> httpx.AsyncClient:
    """获取共享的 HTTP 客户端（线程安全）"""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        async with _client_lock:
            # 双重检查，防止竞争条件
            if _http_client is None or _http_client.is_closed:
                _http_client = httpx.AsyncClient(
                    timeout=httpx.Timeout(30.0, connect=10.0),
                    limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
                )
    return _http_client


async def close_http_client():
    """关闭共享的 HTTP 客户端"""
    global _http_client
    async with _client_lock:
        if _http_client is not None:
            await _http_client.aclose()
            _http_client = None


@dataclass
class OCRResult:
    """OCR 识别结果"""
    text: str
    success: bool
    error: Optional[str] = None


class CloudOCRProvider(ABC):
    """云端 OCR 提供商基类"""

    @abstractmethod
    async def recognize(self, image_bytes: bytes) -> OCRResult:
        """识别图片中的文字"""
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """获取提供商名称"""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """检查是否已配置"""
        pass


class BaiduOCRProvider(CloudOCRProvider):
    """
    百度 OCR API
    - 文档: https://cloud.baidu.com/doc/OCR/s/1k3h7y3db
    - 免费额度: 1000次/月
    """

    def __init__(self):
        self.api_key = settings.baidu_ocr_api_key
        self.secret_key = settings.baidu_ocr_secret_key
        self._access_token: Optional[str] = None
        self._token_expires: float = 0

    def is_configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    def get_provider_name(self) -> str:
        return "baidu"

    async def _get_access_token(self) -> str:
        """获取并缓存 access_token"""
        if self._access_token and time.time() < self._token_expires:
            return self._access_token

        if not self.is_configured():
            raise ValueError("百度 OCR 未配置 API Key")

        client = await get_http_client()

        # 重试机制
        for attempt in range(3):
            try:
                resp = await client.post(
                    "https://aip.baidubce.com/oauth/2.0/token",
                    params={
                        "grant_type": "client_credentials",
                        "client_id": self.api_key,
                        "client_secret": self.secret_key
                    },
                    timeout=10.0
                )
                data = resp.json()

                if "error" in data:
                    raise ValueError(f"百度 OCR 认证失败: {data.get('error_description')}")

                self._access_token = data["access_token"]
                self._token_expires = time.time() + data.get("expires_in", 86400) - 300

                return self._access_token

            except httpx.TimeoutException as e:
                if attempt < 2:
                    logger.warning(f"百度 OCR 认证超时，重试 {attempt + 1}/3")
                    continue
                raise

    async def recognize(self, image_bytes: bytes) -> OCRResult:
        """调用百度 OCR 识别图片"""
        try:
            token = await self._get_access_token()
            base64_image = base64.b64encode(image_bytes).decode()

            client = await get_http_client()

            # 重试机制
            for attempt in range(3):
                try:
                    resp = await client.post(
                        "https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic",
                        params={"access_token": token},
                        data={"image": base64_image},
                        headers={"Content-Type": "application/x-www-form-urlencoded"}
                    )
                    data = resp.json()

                    if "error_code" in data:
                        return OCRResult("", False, data.get("error_msg", "未知错误"))

                    words = [w for item in data.get("words_result", [])
                             if (w := item.get("words", "").strip())]
                    return OCRResult("\n".join(words), True)

                except httpx.TimeoutException as e:
                    if attempt < 2:
                        logger.warning(f"百度 OCR 识别超时，重试 {attempt + 1}/3")
                        continue
                    return OCRResult("", False, f"OCR 超时: {e}")

        except Exception as e:
            logger.error(f"百度 OCR 调用失败: {e}", exc_info=True)
            return OCRResult("", False, "百度 OCR 识别失败")


class TencentOCRProvider(CloudOCRProvider):
    """
    腾讯云 OCR API
    - 文档: https://cloud.tencent.com/document/api/866/33515
    - 免费额度: 1000次/月
    """

    def __init__(self):
        self.secret_id = settings.tencent_ocr_secret_id
        self.secret_key = settings.tencent_ocr_secret_key

    def is_configured(self) -> bool:
        return bool(self.secret_id and self.secret_key)

    def get_provider_name(self) -> str:
        return "tencent"

    def _generate_signature(self, payload: str, timestamp: int) -> dict:
        """生成腾讯云 API 签名"""
        service = "ocr"
        host = "ocr.tencentcloudapi.com"
        algorithm = "TC3-HMAC-SHA256"

        # 步骤1：拼接规范请求串
        http_request_method = "POST"
        canonical_uri = "/"
        canonical_querystring = ""
        ct = "application/json; charset=utf-8"
        canonical_headers = f"content-type:{ct}\nhost:{host}\n"
        signed_headers = "content-type;host"
        hashed_request_payload = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        canonical_request = (
            f"{http_request_method}\n{canonical_uri}\n{canonical_querystring}\n"
            f"{canonical_headers}\n{signed_headers}\n{hashed_request_payload}"
        )

        # 步骤2：拼接待签名字符串
        date = time.strftime("%Y-%m-%d", time.gmtime(timestamp))
        credential_scope = f"{date}/{service}/tc3_request"
        hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = (
            f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
        )

        # 步骤3：计算签名
        secret_date = hmac.new(
            f"TC3{self.secret_key}".encode("utf-8"),
            date.encode("utf-8"),
            hashlib.sha256
        ).digest()
        secret_service = hmac.new(secret_date, service.encode("utf-8"), hashlib.sha256).digest()
        secret_signing = hmac.new(secret_service, "tc3_request".encode("utf-8"), hashlib.sha256).digest()
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        # 步骤4：拼接 Authorization
        authorization = (
            f"{algorithm} Credential={self.secret_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        return {
            "Authorization": authorization,
            "Content-Type": ct,
            "Host": host,
            "X-TC-Timestamp": str(timestamp),
            "X-TC-Version": "2018-11-19",
            "X-TC-Action": "GeneralAccurateOCR",
        }

    async def recognize(self, image_bytes: bytes) -> OCRResult:
        """调用腾讯云 OCR 识别图片"""
        try:
            if not self.is_configured():
                raise ValueError("腾讯云 OCR 未配置 Secret")

            base64_image = base64.b64encode(image_bytes).decode()
            payload = {"ImageBase64": base64_image}
            payload_str = json.dumps(payload)
            timestamp = int(time.time())

            headers = self._generate_signature(payload_str, timestamp)

            client = await get_http_client()

            # 重试机制
            for attempt in range(3):
                try:
                    resp = await client.post(
                        "https://ocr.tencentcloudapi.com",
                        content=payload_str,
                        headers=headers
                    )
                    data = resp.json()

                    if "Response" in data:
                        response = data["Response"]
                        if "Error" in response:
                            return OCRResult("", False, response["Error"].get("Message", "未知错误"))

                        texts = [t for item in response.get("TextDetections", [])
                                 if (t := item.get("DetectedText", "").strip())]
                        return OCRResult("\n".join(texts), True)

                    return OCRResult("", False, "响应格式错误")

                except httpx.TimeoutException as e:
                    if attempt < 2:
                        logger.warning(f"腾讯云 OCR 识别超时，重试 {attempt + 1}/3")
                        continue
                    return OCRResult("", False, f"OCR 超时: {e}")

        except Exception as e:
            logger.error(f"腾讯云 OCR 调用失败: {e}", exc_info=True)
            return OCRResult("", False, "腾讯云 OCR 识别失败")


# 全局实例
_baidu_ocr: Optional[BaiduOCRProvider] = None
_tencent_ocr: Optional[TencentOCRProvider] = None


def get_baidu_ocr() -> BaiduOCRProvider:
    """获取百度 OCR 实例"""
    global _baidu_ocr
    if _baidu_ocr is None:
        _baidu_ocr = BaiduOCRProvider()
    return _baidu_ocr


def get_tencent_ocr() -> TencentOCRProvider:
    """获取腾讯云 OCR 实例"""
    global _tencent_ocr
    if _tencent_ocr is None:
        _tencent_ocr = TencentOCRProvider()
    return _tencent_ocr


def get_available_providers() -> list[str]:
    """获取已配置的云端 OCR 提供商列表"""
    providers = []
    if get_baidu_ocr().is_configured():
        providers.append("baidu")
    if get_tencent_ocr().is_configured():
        providers.append("tencent")
    return providers
