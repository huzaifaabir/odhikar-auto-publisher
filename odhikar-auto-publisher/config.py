"""Central configuration for Odhikar News Auto Publisher.

Bundled, read-only files (icon, selector templates) live beside the code or in
PyInstaller's bundle. Writable data (database, logs, downloads, browser profile)
goes to %LOCALAPPDATA%\\OdhikarNewsAutoPublisher when running as a packaged EXE.
"""
import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "OdhikarNewsAutoPublisher"
else:
    BUNDLE_DIR = Path(__file__).resolve().parent
    DATA_DIR = BUNDLE_DIR

BASE_DIR = BUNDLE_DIR
ASSETS_DIR = BUNDLE_DIR / "assets"
APP_ICON_PATH = ASSETS_DIR / "app_icon.ico"
DOWNLOADS_DIR = DATA_DIR / "downloads"
LOGS_DIR = DATA_DIR / "logs"
BROWSER_PROFILE_DIR = DATA_DIR / "browser_profile"
DB_PATH = DATA_DIR / "publications.db"
SETTINGS_PATH = DATA_DIR / "settings.json"
FACEBOOK_SELECTORS_PATH = BUNDLE_DIR / "config" / "facebook_selectors.json"
LOCK_PORT = 47613  # localhost port used for single-instance detection

LATEST_URL = "https://odhikar.news/latest/"
SITE_BASE = "https://odhikar.news"
ARTICLE_PATH_PATTERN = r"^https://odhikar\.news/\d{4}/\d{2}/\d{2}/[^/]+/?$"

FACEBOOK_URL = "https://www.facebook.com/"
FACEBOOK_PAGE_URL = "https://www.facebook.com/odhikar.news/"
FACEBOOK_PAGE_NAME = "Odhikar News"

REQUEST_TIMEOUT_SECONDS = 30
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
