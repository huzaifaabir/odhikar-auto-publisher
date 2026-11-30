"""One-click publishing pipeline with Test Mode and a separate publish confirmation.

Steps are injected, so each part (fetch, download, publish) can be replaced
or tested independently. Nothing is published unless test_mode is False AND
confirm_publish(summary) returns True.
"""
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import config
import database
from modules.hashtag_generator import generate_hashtags, format_hashtags

log = logging.getLogger("odhikar.pipeline")

Reporter = Callable[[str], None]


@dataclass
class PipelineResult:
    status: str              # 'test_complete', 'cancelled', 'duplicate', 'published',
                             # 'comment_failed', 'failed'
    message: str
    article_url: str = ""
    headline: str = ""
    hashtags: str = ""
    photocard_path: Optional[Path] = None
    post_url: str = ""
    details: dict = field(default_factory=dict)


def build_caption(headline: str, hashtags: str) -> str:
    return f"{headline}\n\n{hashtags}".strip()


def run_pipeline(*, test_mode: bool, confirm_publish: Callable[[dict], bool],
                 report: Reporter, fetch_latest: Callable[[], dict],
                 download_photocard: Callable[[str, Path], Path],
                 publisher_factory: Optional[Callable[[], object]] = None,
                 allow_republish: bool = False, db_path=None,
                 downloads_dir: Path = config.DOWNLOADS_DIR) -> PipelineResult:
    database.init_db(db_path)

    report("Finding latest news...")
    try:
        article = fetch_latest()
    except Exception as exc:
        log.exception("Latest article fetch failed")
        return PipelineResult("failed", f"Could not read the latest news: {exc}")
    url, headline = article["url"], article["headline"]

    if database.is_already_published(url, db_path) and not allow_republish:
        return PipelineResult("duplicate", "This article was already published. "
                              "Nothing was posted.", article_url=url, headline=headline)

    report("Downloading photocard...")
    try:
        downloads_dir.mkdir(parents=True, exist_ok=True)
        photocard = download_photocard(url, downloads_dir)
    except Exception as exc:
        log.exception("Photocard download failed")
        return PipelineResult("failed", f"Photocard not downloaded: {exc}",
                              article_url=url, headline=headline)

    report("Generating hashtags...")
    tags = format_hashtags(generate_hashtags(headline))
    caption = build_caption(headline, tags)
    summary = {"headline": headline, "article_url": url, "hashtags": tags,
               "photocard": str(photocard), "caption": caption,
               "page": config.FACEBOOK_PAGE_URL}

    if test_mode:
        # Test Mode also verifies the Facebook browser session and destination Page,
        # but never opens the composer or performs any publishing action.
        if publisher_factory is None:
            return PipelineResult("failed", "Facebook session check is not configured.",
                                  article_url=url, headline=headline, hashtags=tags,
                                  photocard_path=photocard, details=summary)
        report("Test Mode: checking Facebook login and Odhikar News Page...")
        try:
            with publisher_factory() as fb:
                fb.ensure_logged_in()
                fb.verify_page()
        except Exception as exc:
            log.exception("Facebook Test Mode verification failed")
            return PipelineResult("failed", f"Photocard ready, but Facebook check failed: {exc}",
                                  article_url=url, headline=headline, hashtags=tags,
                                  photocard_path=photocard, details=summary)
        report("Test Mode complete: photocard, caption, Facebook session and Page verified. Nothing was posted.")
        return PipelineResult("test_complete", "Test Mode complete. Nothing was published.",
                              article_url=url, headline=headline, hashtags=tags,
                              photocard_path=photocard, details=summary)

    if not confirm_publish(summary):
        return PipelineResult("cancelled", "Publishing cancelled. Nothing was posted.",
                              article_url=url, headline=headline, hashtags=tags,
                              photocard_path=photocard)

    if publisher_factory is None:
        return PipelineResult("failed", "Facebook publisher is not available.",
                              article_url=url, headline=headline)

    report("Opening Facebook and verifying page...")
    try:
        with publisher_factory() as fb:
            fb.ensure_logged_in()
            fb.verify_page()
            report("Uploading photocard and publishing post...")
            post_url = fb.publish_photo_post(photocard, caption)
            database.record_publication(url, headline, str(photocard), tags, "published",
                                        comment_status="pending", facebook_post_url=post_url,
                                        db_path=db_path)
            report("Posting article link in comment...")
            try:
                fb.post_comment(post_url, url)
            except Exception as exc:
                log.exception("Comment failed; post kept, comment can be retried")
                database.update_comment_status(url, "failed", db_path)
                return PipelineResult("comment_failed",
                                      f"Post published, but comment failed: {exc}. "
                                      "Use Retry Comment; the post will not be re-published.",
                                      article_url=url, headline=headline, hashtags=tags,
                                      photocard_path=photocard, post_url=post_url)
            database.update_comment_status(url, "published", db_path)
    except Exception as exc:
        log.exception("Publishing failed")
        database.record_publication(url, headline, str(photocard), tags, "failed",
                                    comment_status="not_attempted", db_path=db_path)
        return PipelineResult("failed", f"Publishing failed: {exc}", article_url=url,
                              headline=headline, hashtags=tags, photocard_path=photocard)

    report("Completed and verified.")
    return PipelineResult("published", "Post and comment published successfully.",
                          article_url=url, headline=headline, hashtags=tags,
                          photocard_path=photocard, post_url=post_url)
