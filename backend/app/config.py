from pydantic_settings import BaseSettings
from pydantic import model_validator
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "BizToolbox"
    debug: bool = False
    database_url: str = ""
    secret_key: str = ""
    frontend_url: str = "http://localhost:5173"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    dingtalk_app_key: str = ""
    dingtalk_app_secret: str = ""
    dingtalk_redirect_uri: str = ""
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 100           # 默认上传限制（在线工具）
    software_max_upload_size_mb: int = 1024  # 软件管理：1GB
    shared_tool_max_upload_size_mb: int = 300  # 共享工具：300MB
    allowed_extensions: str = ".exe,.zip,.rar,.7z,.msi,.dmg,.pkg,.deb,.rpm,.py,.sh,.bat,.js,.ts,.json,.xml,.yaml,.yml,.txt,.md,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.csv,.log"
    initial_admin_dingtalk_id: str = ""

    # 云端 OCR 配置
    baidu_ocr_api_key: str = ""
    baidu_ocr_secret_key: str = ""
    tencent_ocr_secret_id: str = ""
    tencent_ocr_secret_key: str = ""

    # OCR 选择阈值
    ocr_local_max_pages: int = 5          # 图片页数不超过此值使用本地 OCR
    ocr_local_max_memory_mb: int = 200    # 本地 OCR 内存上限
    ocr_local_time_per_page: float = 2.0  # 本地 OCR 每页预估时间(秒)
    ocr_cloud_time_per_page: float = 0.5  # 云端 OCR 每页预估时间(秒)
    ocr_monthly_quota: int = 1000         # 云端 OCR 每月额度

    # 用户管理
    user_inactive_days: int = 30          # 超过此天数未登录自动停用
    user_cleanup_batch_size: int = 100    # 每次清理的最大用户数

    # 文件转换配置
    max_concurrent_tasks: int = 2         # 最大并发转换任务数（2G内存:2, 4G:3-4, 8G:5-8）

    # 数据库连接池配置
    # 注意：多 worker 模式下，总连接数 = (pool_size + max_overflow) * workers
    db_pool_size: int = 5                 # 连接池核心连接数
    db_max_overflow: int = 5              # 连接池溢出连接数

    # 日志和监控配置
    log_level: str = "INFO"               # 日志级别
    sentry_dsn: str = ""                  # Sentry DSN（可选，用于错误监控）

    @model_validator(mode='after')
    def validate_critical_config(self):
        if not self.secret_key or len(self.secret_key) < 32:
            raise ValueError('secret_key 必须设置且至少 32 个字符')
        if not self.database_url:
            raise ValueError('database_url 必须设置')
        return self

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip() for ext in self.allowed_extensions.split(",") if ext.strip()]

    model_config = {"env_file": ".env"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
