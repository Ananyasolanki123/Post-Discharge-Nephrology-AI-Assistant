import os
import logging

def _create_logger():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    LOG_DIR = os.path.join(BASE_DIR, os.getenv("LOG_DIR", "logs"))
    os.makedirs(LOG_DIR, exist_ok=True)
    LOG_FILE_PATH = os.path.join(LOG_DIR, "system_log.log")

    logger = logging.getLogger("SystemLog")

    if not logger.hasHandlers(): 
        level = os.getenv("LOG_LEVEL", "INFO")
        logger.setLevel(level)
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

        # Console handler
        ch = logging.StreamHandler()
        ch.setFormatter(formatter)
        logger.addHandler(ch)

        # File handler
        fh = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
        fh.setFormatter(formatter)
        logger.addHandler(fh)

        logger.info(f"Logger initialized. Writing logs to: {LOG_FILE_PATH}")

    return logger

logger = _create_logger()
