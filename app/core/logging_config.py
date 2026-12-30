import logging
from typing import TextIO
from pathlib import Path
from datetime import datetime
from app.core.constants import env

LOG_DIR = env.LOG_DIR


def create_upload_logger(upload_id: str, transcript: TextIO | None = None) -> logging.Logger:
    date = datetime.now().strftime("%Y-%m-%d")

    session_dir = LOG_DIR / date
    session_dir.mkdir(parents=True, exist_ok=True)

    log_file = session_dir / f"{upload_id}.log"

    logger = logging.Logger(
        name=f"upload.{upload_id}",
        level=logging.INFO
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    # Write logs to file
    file_handler = logging.FileHandler(
        log_file,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # Continue displaying logs in the terminal
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    if transcript is not None:
        capture = logging.StreamHandler(transcript)
        capture.setFormatter(formatter)
        logger.addHandler(capture)

    return logger


def close_upload_logger(logger: logging.Logger):
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()

if __name__ == "__main__":
    print(f"Log directory: {LOG_DIR}")
