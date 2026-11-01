import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import publish_buffer as pb

VIDEO = "https://res.cloudinary.com/x/video/upload/reel.mp4"


class AssetsTests(unittest.TestCase):
    def test_image_assets_unchanged(self):
        q = pb.assets(["https://a/1.png", "https://a/2.png"])
        self.assertIn('image: { url: "https://a/1.png" }', q)
        self.assertNotIn("video", q)

    def test_video_asset(self):
        q = pb.assets([], video=VIDEO)
        self.assertIn(f'video: {{ url: "{VIDEO}" }}', q)
        self.assertNotIn("image:", q)


class MetaTests(unittest.TestCase):
    def test_post_is_default(self):
        self.assertIn("type: post", pb.meta("instagram"))

    def test_reel_for_both_services(self):
        self.assertIn("type: reel", pb.meta("instagram", "reel"))
        self.assertIn("type: reel", pb.meta("facebook", "reel"))


class CreateTests(unittest.TestCase):
    def test_create_sends_video_reel_query(self):
        captured = {}

        def fake_post(query, variables=None):
            captured["query"] = query
            return {"data": {"createPost": {"post": {"id": "abc123", "text": ""}}}}

        original = pb.post
        pb.post = fake_post
        try:
            pid, err = pb.create("chan", "caption", "2026-11-03T19:30:00+03:00",
                                 service="instagram", video=VIDEO, kind="reel")
        finally:
            pb.post = original
        self.assertEqual((pid, err), ("abc123", None))
        self.assertIn(f'video: {{ url: "{VIDEO}" }}', captured["query"])
        self.assertIn("type: reel", captured["query"])
        self.assertIn("customScheduled", captured["query"])


class ReadyTests(unittest.TestCase):
    def test_ready_with_images(self):
        self.assertTrue(pb.is_ready({"image_urls": ["u"]}))

    def test_ready_with_video(self):
        self.assertTrue(pb.is_ready({"video_url": VIDEO}))

    def test_not_ready(self):
        self.assertFalse(pb.is_ready({}))


if __name__ == "__main__":
    unittest.main()
