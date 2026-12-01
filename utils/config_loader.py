"""
Configuration loader utility.
Loads settings from config/config.json with safe fallback defaults.
"""

import json
import os
from typing import Dict, Any
from utils.logger import logger

# Safe fallback default configuration
DEFAULT_CONFIG: Dict[str, Any] = {
    "gesture_recognition": {
        "confidence_threshold": 0.70,
        "smoothing_frame_count": 5,
        "pinch_threshold_ratio": 0.35,
        "finger_extension_ratio": 1.1
    }
}


def load_config(config_path: str = "config/config.json") -> Dict[str, Any]:
    """
    Loads JSON configuration from file. If file does not exist or is invalid,
    logs a warning and returns DEFAULT_CONFIG.

    Args:
        config_path (str): Path to config JSON file.

    Returns:
        Dict[str, Any]: Configuration dictionary.
    """
    if not os.path.exists(config_path):
        logger.warning(f"Config file '{config_path}' not found. Using default settings.")
        return DEFAULT_CONFIG

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            logger.info(f"Loaded configuration from '{config_path}'.")
            return config
    except Exception as e:
        logger.error(f"Error reading config file '{config_path}': {e}. Falling back to default settings.")
        return DEFAULT_CONFIG
