import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from pathlib import Path


def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """Configures structured rotating logging for Autonomous AI Risk Manager Enterprise backend."""
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        log_dir = "/tmp/logs"

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    # Root Logger
    root_logger = logging.getLogger("riskmanager")
    if root_logger.hasHandlers():
        return root_logger

    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)

    # Rotating File Handler (safely skipped on read-only filesystems)
    try:
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        log_file = Path(log_dir) / "riskmanager.log"
        file_handler = RotatingFileHandler(
            log_file, maxBytes=5 * 1024 * 1024, backupCount=2, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.DEBUG)
        root_logger.addHandler(file_handler)
    except OSError:
        pass

    # Silence verbose third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return root_logger


logger = setup_logging()
