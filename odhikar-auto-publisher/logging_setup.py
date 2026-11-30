"""Process logging to logs/app.log. Passwords and cookies are never logged by this app."""
import logging
from logging.handlers import RotatingFileHandler

import config


def setup_logging() -> None:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(config.LOGS_DIR / "app.log", maxBytes=2_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger("odhikar")
    root.setLevel(logging.INFO)
    if not root.handlers:
        root.addHandler(handler)
