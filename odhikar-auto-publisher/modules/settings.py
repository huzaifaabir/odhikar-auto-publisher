"""User settings stored in the user's data folder (not in the bundle)."""
import json

import config

DEFAULTS = {"test_mode": True, "facebook_page_name": config.FACEBOOK_PAGE_NAME}


def load_settings() -> dict:
    try:
        data = json.loads(config.SETTINGS_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}
    return {**DEFAULTS, **data}


def save_settings(settings: dict) -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.SETTINGS_PATH.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
