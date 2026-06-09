"""
日志配置模块
支持控制台输出和文件轮转
"""
import logging
import logging.config
import os
from app.config import get_settings

settings = get_settings()

LOG_LEVEL = getattr(settings, 'log_level', 'INFO').upper()

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S"
        },
        "verbose": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S"
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": LOG_LEVEL,
            "formatter": "default",
            "stream": "ext://sys.stdout"
        }
    },
    "loggers": {
        "": {
            "level": LOG_LEVEL,
            "handlers": ["console"],
            "propagate": False
        },
        "uvicorn": {
            "level": "INFO",
            "handlers": ["console"],
            "propagate": False
        },
        "uvicorn.access": {
            "level": "WARNING",  # 减少访问日志
            "handlers": ["console"],
            "propagate": False
        },
        "sqlalchemy.engine": {
            "level": "WARNING",  # 减少 SQL 日志
            "handlers": ["console"],
            "propagate": False
        }
    }
}


def setup_logging():
    """初始化日志配置"""
    logging.config.dictConfig(LOGGING_CONFIG)

    # 如果配置了日志目录，添加文件处理器
    log_dir = os.environ.get("BIZTOOLBOX_LOG_DIR", "")
    if log_dir:
        try:
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, "app.log")

            # 添加文件处理器
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,
                encoding="utf-8"
            )
            file_handler.setLevel(LOG_LEVEL)
            file_handler.setFormatter(logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "%Y-%m-%d %H:%M:%S"
            ))

            # 添加到根 logger
            root_logger = logging.getLogger()
            root_logger.addHandler(file_handler)

            logging.getLogger(__name__).info(f"日志文件已启用: {log_file}")
        except Exception as e:
            logging.getLogger(__name__).warning(f"无法创建日志文件: {e}")
