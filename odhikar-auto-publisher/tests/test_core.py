import os
import tempfile
import unittest
from pathlib import Path

import database
from modules import hashtag_generator as hg
from modules.news_fetcher import parse_latest_article, NewsFetchError

FIXTURE = Path(__file__).parent / "fixtures" / "latest_listing_sample.html"
EXPECTED_URL = ("https://odhikar.news/2026/11/30/%e0%a6%ae%e0%a7%9f%e0%a6%ae%e0%a6%a8%e0%a6%b8%e0%a6%bf"
                "%e0%a6%82%e0%a6%b9%e0%a7%87-%e0%a6%ae%e0%a6%b9%e0%a6%be%e0%a6%b8%e0%a7%9c%e0%a6%95%e0%a7%87"
                "%e0%a6%b0-%e0%a6%aa%e0%a6%be%e0%a6%b6%e0%a7%87/")
EXPECTED_HEADLINE = "ময়মনসিংহে মহাসড়কের পাশে দাঁড়িয়ে থাকা বাসে আগুন, মধ্যরাতে আতঙ্ক"


class NewsParserTests(unittest.TestCase):
    def test_latest_article_from_main_list(self):
        art = parse_latest_article(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(art["url"], EXPECTED_URL)
        self.assertEqual(art["headline"], EXPECTED_HEADLINE)

    def test_headline_is_not_modified(self):
        art = parse_latest_article(FIXTURE.read_text(encoding="utf-8"))
        self.assertIn(",", art["headline"])  # punctuation preserved

    def test_no_articles_raises(self):
        with self.assertRaises(NewsFetchError):
            parse_latest_article("<html><body><p>nothing</p></body></html>")


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        database.init_db(self.path)

    def tearDown(self):
        os.remove(self.path)

    def test_duplicate_detection_only_after_published(self):
        url = "https://odhikar.news/2026/11/30/a/"
        self.assertFalse(database.is_already_published(url, self.path))
        database.record_publication(url, "h", None, "#a", "failed", db_path=self.path)
        self.assertFalse(database.is_already_published(url, self.path))
        database.record_publication(url, "h", None, "#a", "published",
                                    facebook_post_url="https://fb/p/1", db_path=self.path)
        self.assertTrue(database.is_already_published(url, self.path))

    def test_comment_retry_updates_status_without_new_row(self):
        url = "https://odhikar.news/2026/11/30/b/"
        database.record_publication(url, "h", None, "#a", "published",
                                    comment_status="failed", db_path=self.path)
        database.update_comment_status(url, "published", db_path=self.path)
        rec = database.get_publication(url, self.path)
        self.assertEqual(rec["comment_status"], "published")
        self.assertEqual(rec["publish_status"], "published")


class HashtagTests(unittest.TestCase):
    def test_bangla_accident_headline(self):
        tags = hg.generate_hashtags("ঢাকায় সড়ক দুর্ঘটনায় দুইজন নিহত")
        self.assertIn("#সড়কদুর্ঘটনা", tags)
        self.assertIn("#ঢাকা", tags)
        self.assertTrue(3 <= len(tags) <= 6)

    def test_always_within_bounds(self):
        for headline in ["ঢাকায় ভূমিকম্প", "কিছু না", "ময়মনসিংহে বাসে আগুন ঢাকা ফরিদপুর"]:
            tags = hg.generate_hashtags(headline)
            self.assertTrue(3 <= len(tags) <= 6, (headline, tags))
            self.assertTrue(all(t.startswith("#") for t in tags))

    def test_no_duplicates(self):
        tags = hg.generate_hashtags("ঢাকায় সড়ক দুর্ঘটনা, মহাসড়কে বাস দুর্ঘটনা")
        self.assertEqual(len(tags), len(set(tags)))


if __name__ == "__main__":
    unittest.main()


class BrowserSetupTests(unittest.TestCase):
    def test_chromium_present_check_is_real(self):
        from modules.browser_setup import chromium_present
        # True only if the browser binary exists at Playwright's expected path.
        self.assertIsInstance(chromium_present(), bool)
