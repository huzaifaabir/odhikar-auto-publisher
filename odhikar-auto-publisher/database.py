"""SQLite publication history and duplicate prevention."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS publications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_url TEXT NOT NULL UNIQUE,
    headline TEXT NOT NULL,
    photocard_path TEXT,
    hashtags TEXT,
    published_at TEXT NOT NULL,
    facebook_post_url TEXT,
    publish_status TEXT NOT NULL,
    comment_status TEXT NOT NULL
);
"""


@contextmanager
def connect(db_path=None):
    path = db_path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True) if hasattr(path, "parent") else None
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)  # idempotent; guarantees the table exists on fresh installs
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path=None) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def is_already_published(article_url: str, db_path=None) -> bool:
    """True only when the post was actually published (status 'published')."""
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT publish_status FROM publications WHERE article_url = ?",
            (article_url,),
        ).fetchone()
    return row is not None and row["publish_status"] == "published"


def get_publication(article_url: str, db_path=None) -> Optional[dict]:
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM publications WHERE article_url = ?", (article_url,)
        ).fetchone()
    return dict(row) if row else None


def get_last_publication(db_path=None) -> Optional[dict]:
    with connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM publications ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return dict(row) if row else None


def record_publication(article_url, headline, photocard_path, hashtags,
                       publish_status, comment_status="pending",
                       facebook_post_url=None, db_path=None) -> None:
    """Insert or update the record for an article URL (URL is unique)."""
    now = datetime.now().isoformat(timespec="seconds")
    with connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO publications (article_url, headline, photocard_path, hashtags,
                published_at, facebook_post_url, publish_status, comment_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(article_url) DO UPDATE SET
                headline=excluded.headline,
                photocard_path=excluded.photocard_path,
                hashtags=excluded.hashtags,
                published_at=excluded.published_at,
                facebook_post_url=COALESCE(excluded.facebook_post_url, publications.facebook_post_url),
                publish_status=excluded.publish_status,
                comment_status=excluded.comment_status
            """,
            (article_url, headline, photocard_path, hashtags, now,
             facebook_post_url, publish_status, comment_status),
        )


def update_comment_status(article_url, comment_status, db_path=None) -> None:
    with connect(db_path) as conn:
        conn.execute(
            "UPDATE publications SET comment_status = ? WHERE article_url = ?",
            (comment_status, article_url),
        )
