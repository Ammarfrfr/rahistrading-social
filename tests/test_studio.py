import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio import collect_reels, has_cloudinary, latest_week_plan


class CollectReelsTests(unittest.TestCase):
    def test_collects_only_reel_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "out" / "01-kitchen-reel-b").mkdir(parents=True)
            (root / "out" / "01-kitchen-reel-b" / "reel.mp4").write_bytes(b"x")
            (root / "out" / "01-kitchen-reel-b" / "post.json").write_text(json.dumps({
                "id": "01-kitchen-reel", "variant": "b", "reel": "reel.mp4",
                "instagram": "caption", "status": "draft"}))
            (root / "out" / "02-carousel").mkdir()
            (root / "out" / "02-carousel" / "post.json").write_text(json.dumps({"id": "02-carousel"}))
            (root / "out" / "03-orphan").mkdir()
            (root / "out" / "03-orphan" / "post.json").write_text(json.dumps({
                "id": "03-orphan", "reel": "reel.mp4"}))

            reels = collect_reels(root)
            self.assertEqual(len(reels), 1)
            r = reels[0]
            self.assertEqual(r["dir"], "01-kitchen-reel-b")
            self.assertEqual(r["video"], "out/01-kitchen-reel-b/reel.mp4")
            self.assertEqual(r["instagram"], "caption")


class WeekPlanTests(unittest.TestCase):
    def test_latest_plan_is_chosen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "schedule").mkdir()
            (root / "schedule" / "plan-tier.json").write_text('[{"id": "tier"}]')  # old format, not a week plan
            (root / "schedule" / "plan-2026-11-02.json").write_text('{"week":"a"}')
            (root / "schedule" / "plan-2026-12-01.json").write_text('{"week":"b"}')
            self.assertEqual(latest_week_plan(root)["week"], "b")

    def test_none_when_no_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "schedule").mkdir()
            self.assertIsNone(latest_week_plan(root))


class CloudinaryFlagTests(unittest.TestCase):
    def test_preset_or_signed_credentials(self):
        self.assertTrue(has_cloudinary({"CLOUDINARY_CLOUD_NAME": "c", "CLOUDINARY_UPLOAD_PRESET": "p"}))
        self.assertTrue(has_cloudinary({"CLOUDINARY_CLOUD_NAME": "c",
                                        "CLOUDINARY_API_KEY": "k", "CLOUDINARY_API_SECRET": "s"}))
        self.assertFalse(has_cloudinary({"CLOUDINARY_CLOUD_NAME": "c"}))
        self.assertFalse(has_cloudinary({}))


if __name__ == "__main__":
    unittest.main()
