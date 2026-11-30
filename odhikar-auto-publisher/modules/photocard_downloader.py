"""Download the actual photocard opened by the article's 'ফটোকার্ড' control.

This implementation deliberately fails closed: it only saves an image that is
opened by the photocard control (modal/new tab/direct image link). It never
falls back to the article's hero image.
"""
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import logging
import re

import config

log = logging.getLogger("odhikar.photocard")
LABEL = "ফটোকার্ড"


class PhotocardNotConfigured(RuntimeError):
    """The article did not expose a verifiable photocard image."""


def _safe_extension(url: str, content_type: str = "") -> str:
    ext = Path(urlparse(url).path).suffix.lower()
    if ext in {".jpg", ".jpeg", ".png", ".webp"}:
        return ".jpg" if ext == ".jpeg" else ext
    if "png" in content_type:
        return ".png"
    if "webp" in content_type:
        return ".webp"
    if "jpeg" in content_type or "jpg" in content_type:
        return ".jpg"
    return ".jpg"


def download_photocard(article_url: str, dest_dir: Path) -> Path:
    """Open article, activate its photocard control, and save the resulting image."""
    from playwright.sync_api import sync_playwright

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    profile = config.BROWSER_PROFILE_DIR / "photocard"
    profile.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            str(profile), headless=True, accept_downloads=True,
            viewport={"width": 1365, "height": 900},
            user_agent=config.USER_AGENT,
        )
        try:
            page = browser.pages[0] if browser.pages else browser.new_page()
            page.goto(article_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1500)

            # Prefer a visible exact/partial text control, not arbitrary images.
            candidates = page.get_by_text(LABEL, exact=False)
            visible = []
            for i in range(min(candidates.count(), 30)):
                item = candidates.nth(i)
                try:
                    if item.is_visible():
                        visible.append(item)
                except Exception:
                    continue
            if not visible:
                raise PhotocardNotConfigured("Article page-e দৃশ্যমান 'ফটোকার্ড' বাটন/লিংক পাওয়া যায়নি।")

            control = visible[0]
            direct_href = control.evaluate("e => (e.closest('a[href]') || {}).href || ''")
            before_pages = set(id(pg) for pg in browser.pages)
            before_images = set(page.locator("img").evaluate_all("els => els.map(e => e.currentSrc || e.src)"))

            download = None
            try:
                with page.expect_download(timeout=3500) as download_info:
                    try:
                        control.scroll_into_view_if_needed(timeout=5000)
                        control.click(timeout=8000)
                    except Exception:
                        # Some implementations attach the click to the containing button.
                        control.locator("xpath=ancestor-or-self::*[self::button or @role='button'][1]").click(timeout=5000)
                download = download_info.value
            except Exception as exc:
                # Most photocard controls open a lightbox or a new tab, not a file download.
                log.info("Photocard control did not trigger a direct download: %s", exc)
            if download is not None:
                suggested = Path(download.suggested_filename).name
                target = dest_dir / (suggested if Path(suggested).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"} else "odhikar_photocard.jpg")
                download.save_as(str(target))
                if target.exists() and target.stat().st_size > 10_000:
                    return target

            # No browser download: inspect only new tabs, modal/lightbox images,
            # or the image link explicitly attached to the clicked photocard control.
            page.wait_for_timeout(1800)
            new_pages = [pg for pg in browser.pages if id(pg) not in before_pages]
            sources = []
            for pg in new_pages:
                try:
                    pg.wait_for_load_state("domcontentloaded", timeout=5000)
                    if re.search(r"\.(jpe?g|png|webp)(?:\?|$)", pg.url, re.I):
                        sources.append((pg, pg.url))
                    for src in pg.locator("img").evaluate_all("els => els.filter(e => e.naturalWidth >= 500 && e.naturalHeight >= 300).map(e => e.currentSrc || e.src)"):
                        sources.append((pg, src))
                except Exception:
                    pass

            # Modal image must have appeared after clicking the control.
            try:
                modal_srcs = page.locator("[role='dialog'] img, .modal img, .lightbox img, .mfp-content img, dialog img").evaluate_all(
                    "els => els.filter(e => e.naturalWidth >= 500 && e.naturalHeight >= 300).map(e => e.currentSrc || e.src)")
                sources.extend((page, src) for src in modal_srcs)
            except Exception:
                pass

            if direct_href and re.search(r"\.(jpe?g|png|webp)(?:\?|$)", direct_href, re.I):
                sources.append((page, direct_href))

            # Deduplicate and download only a source tied to the opened photocard.
            seen = set()
            for source_page, src in sources:
                if not src or src in seen or src in before_images:
                    continue
                seen.add(src)
                try:
                    response = source_page.request.get(src, headers={"Referer": article_url}, timeout=30000)
                    if not response.ok:
                        continue
                    ctype = response.headers.get("content-type", "")
                    if not ctype.startswith("image/"):
                        continue
                    body = response.body()
                    if len(body) < 10_000:
                        continue
                    ext = _safe_extension(src, ctype)
                    digest = hashlib.sha1(src.encode("utf-8")).hexdigest()[:10]
                    target = dest_dir / f"odhikar_photocard_{digest}{ext}"
                    target.write_bytes(body)
                    return target
                except Exception as exc:
                    log.warning("Could not download photocard candidate %s: %s", src, exc)

            raise PhotocardNotConfigured(
                "'ফটোকার্ড' control click করা হয়েছে, কিন্তু তার সঙ্গে সম্পর্কিত downloadable image শনাক্ত করা যায়নি। "
                "ভুল ছবি প্রকাশ এড়াতে প্রক্রিয়াটি বন্ধ করা হয়েছে।"
            )
        finally:
            browser.close()
