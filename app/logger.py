import logging
import sys
from enum import StrEnum


class LogColor(StrEnum):
    """Color code for logger."""

    NORMAL = "\033[0m"
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    PURPLE = "\033[35m"
    CYAN = "\033[36m"
    GREY = "\033[37m"
    BLOOD = "\033[41m"


class LogStyle(StrEnum):
    """Style code logger."""

    BOLD = "\033[1m"
    ULINE = "\033[4m"
    BLINK = "\033[5m"
    INVERT = "\033[7m"
    RESET = "\x1b[0m"


class LocalFormatter(logging.Formatter):
    """Formatter for local logger."""

    def __init__(self) -> None:
        """Initialize local logger formatter."""
        super().__init__()
        base = (
            f"{LogColor.GREEN}%(asctime)s{LogStyle.RESET}"
            " | "
            f"{{color}}%(levelname)-8s{LogStyle.RESET}"
            " | "
            f"{LogColor.CYAN}%(name)s{LogStyle.RESET}"
            ":"
            f"{LogColor.CYAN}%(funcName)s{LogStyle.RESET}"
            ":"
            f"{LogColor.CYAN}%(lineno)s{LogStyle.RESET}"
            " - "
            f"{{color}}%(message)s{LogStyle.RESET}"
        )
        self.formats = {
            logging.DEBUG: base.format(color=LogColor.BLUE + LogStyle.BOLD),
            logging.INFO: base.format(color=LogColor.NORMAL + LogStyle.BOLD),
            logging.WARNING: base.format(color=LogColor.YELLOW + LogStyle.BOLD),
            logging.ERROR: base.format(color=LogColor.RED + LogStyle.BOLD),
            logging.CRITICAL: base.format(color=LogColor.BLOOD + LogStyle.BOLD),
        }

    def format(self, record: logging.LogRecord) -> str:
        """Style for local logger.

        Args:
            record (logging.LogRecord): Raw log

        Returns:
            str: Log format for local

        """
        fmt = self.formats.get(record.levelno)
        formatter = logging.Formatter(fmt)

        return formatter.format(record)


class Logger(logging.Logger):
    """Logger.

    Examples:
        >>> from tools.logger import Logger
        >>>
        >>>
        >>> logger = Logger(__name__)
        >>> logger.info("Logger")

    """

    def __init__(self, name: str) -> None:
        """Initialize local logger formatter.

        Args:
            name (str): Logger name
            log_type (LogType, optional): Local or something.
                                          Defaults to LogType.LOCAL.

        """
        super().__init__(name=name)

        formatter = LocalFormatter()
        handler = logging.StreamHandler(stream=sys.stdout)

        handler.setFormatter(formatter)
        self.addHandler(handler)
