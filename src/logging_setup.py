from __future__ import annotations

import logging
import logging.config
from pathlib import Path

import yaml

DEFAULT_CONFIG_PATH = Path("configs/logging.yaml")


def setup_logging(config_path: Path | str = DEFAULT_CONFIG_PATH) -> None:
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Logging config not found: {config_path}")

    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    with config_path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    logging.config.dictConfig(config)


def get_logger(name: str = "trendbooks") -> logging.Logger:
    return logging.getLogger(name)
