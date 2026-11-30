"""Facebook publishing through a dedicated persistent browser session.

The Windows Facebook Store app's login is not automatically shared with browser
automation. The user signs in once in this app's browser profile. Publishing is
fail-closed unless the expected Page and the required controls can be verified.
"""
import logging
import re
from pathlib import Path

import config

log = logging.getLogger("odhikar.facebook")


class SelectorsNotVerified(RuntimeError):
    """Facebook UI changed or could not be identified safely."""


class PublishError(RuntimeError):
    """A publishing step did not complete or could not be verified."""


class FacebookPublisher:
    def __init__(self, selectors=None, page_name: str = config.FACEBOOK_PAGE_NAME):
        self.sel = selectors or {}
        self.page_name = page_name
        self._pw = None
        self._ctx = None
        self.page = None

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        profile = config.BROWSER_PROFILE_DIR / "facebook"
        profile.mkdir(parents=True, exist_ok=True)
        self._ctx = self._pw.chromium.launch_persistent_context(
            str(profile), headless=False, accept_downloads=True,
            viewport={"width": 1365, "height": 900})
        self.page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()
        return self

    def __exit__(self, *exc):
        if self._ctx:
            self._ctx.close()
        if self._pw:
            self._pw.stop()

    def ensure_logged_in(self) -> None:
        self.page.goto(config.FACEBOOK_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(2500)
        if "login" in self.page.url.lower() or self.page.locator("input[name='pass']").count():
            raise PublishError(
                "এই অ্যাপের Facebook browser profile-এ লগইন করা নেই। Browser window-তে নিজে লগইন করে "
                "আবার চেষ্টা করুন। Facebook Windows app-এর login আলাদা হতে পারে।"
            )

    def verify_page(self) -> None:
        # Verify the actual Page identity from rendered page text and URL.
        current_url = self.page.url.lower()
        body = self.page.locator("body").inner_text(timeout=15000)
        if self.page_name.casefold() not in body.casefold() and "odhikar.news" not in current_url:
            raise PublishError(
                f"Odhikar News Page নিশ্চিত করা যায়নি। বর্তমান URL: {self.page.url}. কিছুই প্রকাশ করা হয়নি।"
            )
        if "odhikar.news" not in current_url and "odhikar news" not in body.casefold():
            raise PublishError("সঠিক Odhikar News Page-এ নেই। কিছুই প্রকাশ করা হয়নি।")

    def _click_first(self, locators, label: str):
        for locator in locators:
            try:
                if locator.count() == 1 and locator.is_visible():
                    locator.click(timeout=8000)
                    return
            except Exception:
                continue
        raise SelectorsNotVerified(f"Facebook-এর '{label}' control নির্ভরযোগ্যভাবে শনাক্ত করা যায়নি।")

    def publish_photo_post(self, image_path: Path, caption: str) -> str:
        # Use accessible labels and visible text; ambiguity causes a safe stop.
        self._click_first([
            self.page.get_by_role("button", name=re.compile(r"create post|পোস্ট তৈরি|what's on your mind|আপনি কী ভাবছেন", re.I)),
            self.page.get_by_text(re.compile(r"what's on your mind|আপনি কী ভাবছেন", re.I), exact=False),
        ], "Create post")
        self.page.wait_for_timeout(1000)

        photo = self.page.get_by_role("button", name=re.compile(r"photo/video|ছবি/ভিডিও|ছবি বা ভিডিও", re.I))
        if photo.count() == 1:
            photo.click(timeout=8000)
        file_input = self.page.locator("input[type='file']")
        if file_input.count() < 1:
            raise SelectorsNotVerified("Facebook photo upload input পাওয়া যায়নি।")
        file_input.first.set_input_files(str(image_path))
        self.page.wait_for_timeout(1800)

        textboxes = self.page.get_by_role("textbox")
        visible_boxes = []
        for i in range(min(textboxes.count(), 20)):
            item = textboxes.nth(i)
            try:
                if item.is_visible() and item.is_editable():
                    visible_boxes.append(item)
            except Exception:
                pass
        if len(visible_boxes) != 1:
            raise SelectorsNotVerified("Caption box এককভাবে শনাক্ত করা যায়নি; নিরাপত্তার জন্য পোস্ট বন্ধ রাখা হয়েছে।")
        visible_boxes[0].fill(caption)

        post_buttons = self.page.get_by_role("button", name=re.compile(r"^(post|পোস্ট)$", re.I))
        self._click_first([post_buttons], "Post")
        self.page.wait_for_timeout(7000)

        # A permalink is required before the comment stage; do not guess a URL.
        links = self.page.locator("a[href]").evaluate_all(
            "els => els.map(a => a.href).filter(h => /facebook\\.com\\/(?:[^/]+\\/posts\\/|photo\\.php|permalink\\.php)/i.test(h))")
        unique = list(dict.fromkeys(links))
        if len(unique) != 1:
            raise PublishError("পোস্ট পাঠানো হয়েছে কি না নিশ্চিত হওয়া যায়নি: নির্দিষ্ট পোস্টের permalink পাওয়া যায়নি।")
        return unique[0]

    def post_comment(self, post_url: str, text: str) -> None:
        self.page.goto(post_url, wait_until="domcontentloaded", timeout=60000)
        boxes = self.page.get_by_role("textbox")
        candidates = []
        for i in range(min(boxes.count(), 30)):
            box = boxes.nth(i)
            try:
                if box.is_visible() and box.is_editable():
                    candidates.append(box)
            except Exception:
                pass
        if len(candidates) != 1:
            raise SelectorsNotVerified("Comment box এককভাবে শনাক্ত করা যায়নি।")
        candidates[0].fill(text)
        candidates[0].press("Enter")
        self.page.wait_for_timeout(3500)
        if self.page.get_by_text(text, exact=True).count() < 1:
            raise PublishError("কমেন্ট প্রকাশের পর সেটি যাচাই করা যায়নি।")


def load_selectors(path=None):
    # Kept for compatibility with the GUI. No brittle selectors are hardcoded;
    # the publisher uses visible accessible controls and fails closed if ambiguous.
    return {}
