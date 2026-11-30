"""Diagnostic probe: records how the 'ফটোকার্ড' button on an Odhikar article works.

Normally run via probe_photocard.bat. Optional direct use:
    python tools/probe_photocard.py ["<article URL>"]
It writes logs/photocard_probe_<timestamp>.json and prints a summary.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

LABEL = "ফটোকার্ড"


def main(article_url: str) -> None:
    report = {"article_url": article_url, "started": datetime.now().isoformat(),
              "candidates": [], "image_responses": [], "popups": [], "downloads": []}

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(config.BROWSER_PROFILE_DIR / "probe"), headless=False,
            accept_downloads=True, viewport={"width": 1280, "height": 900})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        def on_response(resp):
            ctype = resp.headers.get("content-type", "")
            if ctype.startswith("image/") or "photocard" in resp.url.lower():
                report["image_responses"].append({"url": resp.url, "type": ctype, "status": resp.status})

        ctx.on("response", on_response)
        ctx.on("page", lambda pg: report["popups"].append(pg.url))
        page.on("download", lambda d: report["downloads"].append({"name": d.suggested_filename, "url": d.url}))

        page.goto(article_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_load_state("networkidle", timeout=60000)

        locator = page.get_by_text(LABEL, exact=False)
        count = locator.count()
        report["label_matches"] = count
        for i in range(count):
            el = locator.nth(i)
            report["candidates"].append({
                "tag_outer_html": el.evaluate("e => e.outerHTML.slice(0, 1500)"),
                "closest_anchor_href": el.evaluate("e => (e.closest('a')||{}).href || null"),
                "parent_outer_html": el.evaluate("e => (e.parentElement||e).outerHTML.slice(0, 1500)"),
                "visible": el.is_visible(),
            })

        if count:
            target = locator.first
            target.scroll_into_view_if_needed()
            target.click(timeout=10000)
            page.wait_for_timeout(5000)
            report["after_click_dialogs"] = page.evaluate(
                "() => Array.from(document.querySelectorAll('[role=dialog], .modal, .lightbox, .mfp-content, dialog'))"
                ".map(d => d.outerHTML.slice(0, 800))")
            report["after_click_imgs"] = page.evaluate(
                "() => Array.from(document.images).map(i => ({src: i.currentSrc||i.src, w: i.naturalWidth, h: i.naturalHeight}))"
                ".filter(i => i.w > 400 || i.h > 400)")
        ctx.close()

    out = config.LOGS_DIR / f"photocard_probe_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Label matches: {report.get('label_matches', 0)}")
    print(f"Image responses: {len(report['image_responses'])}, popups: {len(report['popups'])}, downloads: {len(report['downloads'])}")
    print(f"Report written to: {out}")


if __name__ == "__main__":
    from modules.news_fetcher import fetch_latest_article
    url = sys.argv[1] if len(sys.argv) > 1 else fetch_latest_article()["url"]
    print(f"Article: {url}")
    main(url)
