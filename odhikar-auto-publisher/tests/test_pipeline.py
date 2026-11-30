import os
import tempfile
import unittest
from pathlib import Path

import database
from modules.pipeline import run_pipeline

URL = "https://odhikar.news/2026/11/30/test-article/"
ARTICLE = {"url": URL, "headline": "ঢাকায় সড়ক দুর্ঘটনায় দুইজন নিহত"}


class FakePublisher:
    def __init__(self, post_url="https://www.facebook.com/p/1", fail_comment=False,
                 fail_post=False, wrong_page=False):
        self.post_url, self.fail_comment, self.fail_post = post_url, fail_comment, fail_post
        self.wrong_page = wrong_page
        self.posted = []
        self.comments = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ensure_logged_in(self):
        pass

    def verify_page(self):
        if self.wrong_page:
            raise RuntimeError("Wrong page selected")

    def publish_photo_post(self, image, caption):
        if self.fail_post:
            raise RuntimeError("upload failed")
        self.posted.append(caption)
        return self.post_url

    def post_comment(self, post_url, text):
        if self.fail_comment:
            raise RuntimeError("comment box missing")
        self.comments.append((post_url, text))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.tmp = tempfile.mkdtemp()
        self.msgs = []

    def tearDown(self):
        os.remove(self.db)

    def run_it(self, publisher=None, test_mode=False, confirm=lambda s: True, download=None):
        pub = publisher or FakePublisher()
        dl = download or (lambda url, d: Path(self.tmp) / "card.jpg")
        return run_pipeline(
            test_mode=test_mode, confirm_publish=confirm, report=self.msgs.append,
            fetch_latest=lambda: ARTICLE, download_photocard=dl,
            publisher_factory=lambda: pub, db_path=self.db,
            downloads_dir=Path(self.tmp)), pub

    def test_test_mode_never_publishes(self):
        res, pub = self.run_it(test_mode=True, confirm=lambda s: self.fail("must not ask"))
        self.assertEqual(res.status, "test_complete")
        self.assertEqual(pub.posted, [])
        self.assertFalse(database.is_already_published(URL, self.db))

    def test_cancel_confirmation_publishes_nothing(self):
        res, pub = self.run_it(confirm=lambda s: False)
        self.assertEqual(res.status, "cancelled")
        self.assertEqual(pub.posted, [])

    def test_success_records_post_and_comment(self):
        res, pub = self.run_it()
        self.assertEqual(res.status, "published")
        self.assertEqual(len(pub.posted), 1)
        self.assertIn(ARTICLE["headline"], pub.posted[0])
        self.assertEqual(pub.comments, [(pub.post_url, URL)])
        rec = database.get_publication(URL, self.db)
        self.assertEqual((rec["publish_status"], rec["comment_status"]), ("published", "published"))

    def test_duplicate_blocks_second_run(self):
        self.run_it()
        res, pub = self.run_it()
        self.assertEqual(res.status, "duplicate")
        self.assertEqual(pub.posted, [])

    def test_comment_failure_keeps_post_and_does_not_republish(self):
        res, pub = self.run_it(publisher=FakePublisher(fail_comment=True))
        self.assertEqual(res.status, "comment_failed")
        rec = database.get_publication(URL, self.db)
        self.assertEqual(rec["publish_status"], "published")
        self.assertEqual(rec["comment_status"], "failed")
        self.assertEqual(len(pub.posted), 1)

    def test_wrong_page_stops_before_posting(self):
        res, pub = self.run_it(publisher=FakePublisher(wrong_page=True))
        self.assertEqual(pub.posted, [])
        self.assertFalse(database.is_already_published(URL, self.db))

    def test_photocard_failure_publishes_nothing(self):
        def failed_download(url, dest):
            raise RuntimeError("photocard control did not expose an image")
        res, pub = self.run_it(download=failed_download)
        self.assertEqual(res.status, "failed")
        self.assertIn("Photocard not downloaded", res.message)
        self.assertEqual(pub.posted, [])

    def test_test_mode_checks_facebook_page_without_posting(self):
        res, pub = self.run_it(test_mode=True, publisher=FakePublisher(wrong_page=True))
        self.assertEqual(res.status, "failed")
        self.assertEqual(pub.posted, [])
        self.assertFalse(database.is_already_published(URL, self.db))


if __name__ == "__main__":
    unittest.main()
