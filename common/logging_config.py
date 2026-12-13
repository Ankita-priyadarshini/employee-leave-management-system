import logging
import time
import traceback

from pathlib import Path
from logging.handlers import RotatingFileHandler


class SafeLogFormatter(logging.Formatter):
    converter = time.gmtime

    def formatException(self, exc_info):
        exception_type = exc_info[0]
        exception_traceback = exc_info[2]

        frames = traceback.extract_tb(
            exception_traceback
        )

        lines = ["Traceback (most recent call last):"]

        for frame in frames:
            lines.append(
                f'  File "{frame.filename}", '
                f'line {frame.lineno}, '
                f'in {frame.name}'
            )

        lines.append(exception_type.__name__)

        return "\n".join(lines)


def configure_logging(app, service_name):
    log_level = str(
        app.config.get("LOG_LEVEL", "INFO")
    ).upper()

    allowed_levels = {
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    }

    if log_level not in allowed_levels:
        raise RuntimeError(
            "Invalid LOG_LEVEL configuration."
        )

    logger = app.logger
    logger.setLevel(log_level)

    if app.testing:
        return

    logger.propagate = False

    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    formatter = SafeLogFormatter(
        fmt=(
            "%(asctime)sZ "
            "level=%(levelname)s "
            f"service={service_name} "
            "%(message)s"
        ),
        datefmt="%Y-%m-%dT%H:%M:%S"
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    log_directory = Path(
        app.config["LOG_DIR"]
    )

    log_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    file_handler = RotatingFileHandler(
        filename=log_directory / f"{service_name}.log",
        maxBytes=app.config["LOG_MAX_BYTES"],
        backupCount=app.config["LOG_BACKUP_COUNT"],
        encoding="utf-8"
    )

    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)