import logging
import sys

def setup_logger(name: str = "MultimodalControl", level: int = logging.INFO) -> logging.Logger:
    """
    Configures and returns a standardized logger instance.

    Args:
        name (str): Name of the logger instance.
        level (int): Logging level (e.g., logging.INFO, logging.ERROR).

    Returns:
        logging.Logger: Configured logger object.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid adding duplicate handlers if logger is already configured
    if not logger.handlers:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Standard log output format: Timestamp - Level - Module - Message
        formatter = logging.Formatter(
            fmt="%(asctime)s | [%(levelname)s] | %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger

# Global default logger instance for easy import across modules
logger = setup_logger()
