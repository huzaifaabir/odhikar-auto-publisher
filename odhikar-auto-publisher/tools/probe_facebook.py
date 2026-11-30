"""Diagnostic: checks the Facebook browser session and records the page's publishing UI.

Uses a dedicated persistent browser profile. If you are not logged in, log in
manually in the opened window; this software never reads or stores your password.
Writes logs/facebook_probe_<timestamp>.json.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

PROBE_SELECTORS = [
    "input[name='email']", "input[name='pass']",          # login form
    "[aria-label*='Create']", "[aria-label*='Photo']",      # composer / photo
    "[aria-label*='পোস্ট']", "[aria-label*='ছবি']",
    "div[role='textbox']",                                   # composer text box
]


def main() -> None:
    report = {"page_url": config.FACEBOOK_PAGE_URL, "started": datetime.now().isoformat()}
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(config.BROWSER_PROFILE_DIR / "facebook"), headless=False,
            viewport={"width": 1280, "height": 900})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(config.FACEBOOK_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(6000)
        report["login_page_detected_initially"] = page.locator("input[name='pass']").count() > 0
        if report["login_page_detected_initially"]:
            input("Log in in the browser window, open the Odhikar News Page, then press Enter here...")
            page.wait_for_timeout(3000)
        report["final_url"] = page.url
        report["title"] = page.title()
        report["selector_counts"] = {s: page.locator(s).count() for s in PROBE_SELECTORS}
        report["aria_labels_sample"] = page.evaluate(
            "() => Array.from(document.querySelectorAll('[aria-label]')).slice(0, 300)"
            ".map(e => e.getAttribute('aria-label')).filter(Boolean)")
        ctx.close()
    out = config.LOGS_DIR / f"facebook_probe_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Facebook probe written to: {out}")


if __name__ == "__main__":
    main()
