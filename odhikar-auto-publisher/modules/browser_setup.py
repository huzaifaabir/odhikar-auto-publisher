"""Installs Playwright's Chromium using the Playwright driver bundled with the app.

Used by the installer (`OdhikarNewsAutoPublisher.exe --install-browser`) so end
users never need Python, pip, or a terminal.
"""
import logging
import subprocess
import sys

from playwright._impl._driver import compute_driver_executable

log = logging.getLogger("odhikar.browser_setup")


def install_chromium() -> int:
    node, cli = compute_driver_executable()
    log.info("Installing Chromium via %s", cli)
    kwargs = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    proc = subprocess.run([node, cli, "install", "chromium"],
                          capture_output=True, text=True, **kwargs)
    log.info("Chromium install exit code %s", proc.returncode)
    if proc.stdout:
        log.info(proc.stdout.strip()[-2000:])
    if proc.returncode != 0:
        log.error(proc.stderr.strip()[-2000:])
        return proc.returncode
    return 0 if chromium_present() else 1


def chromium_present() -> bool:
    """Exit code alone is not trusted: confirm the browser binary really exists."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        exe = p.chromium.executable_path
    from pathlib import Path
    present = Path(exe).exists()
    log.info("Chromium present at %s: %s", exe, present)
    return present
