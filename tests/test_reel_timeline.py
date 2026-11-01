import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reel import build_timeline, load_recipe

HERE = Path(__file__).resolve().parents[1]
REAL = HERE / "reels" / "01-kitchen-reel.json"
KITCHEN = HERE / "data" / "WhatsApp Video 2026-10-26 at 19.08.47.mp4"


class TimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe = load_recipe(REAL)
        cls.a = build_timeline(cls.recipe, "a")
        cls.b = build_timeline(cls.recipe, "b")

    def test_total_is_32(self):
        for tl in (self.a, self.b):
            self.assertAlmostEqual(tl["total"], 32.0, places=2)

    def test_variant_a_hook_shot(self):
        seg = self.a["segments"][0]
        self.assertEqual(seg["shot"], "hook_face")
        self.assertEqual(seg["source"], KITCHEN)
        self.assertAlmostEqual(seg["start"], 5.0)
        self.assertAlmostEqual(seg["dur"], 3.0)

    def test_variant_b_hook_shot(self):
        self.assertEqual(self.b["segments"][0]["shot"], "hook_clean")

    def test_shared_beats_identical(self):
        self.assertEqual(self.a["segments"][1:], self.b["segments"][1:])
        self.assertEqual(len(self.a["segments"]), 7)  # hook + 6 beats

    def test_cta_overlay_only_for_image_variant(self):
        self.assertEqual(len(self.a["overlays"]), 6)
        cta = self.a["overlays"][-1]
        self.assertEqual(cta["id"], "cta")
        self.assertAlmostEqual(cta["from"], 27.0)
        self.assertAlmostEqual(cta["dur"], 5.0)
        self.assertEqual(cta["ar"], self.recipe["endcard"]["ar"])
        self.assertEqual(len(self.b["overlays"]), 5)
        self.assertNotIn("cta", [o["id"] for o in self.b["overlays"]])

    def test_endcard_spec(self):
        self.assertEqual(self.a["endcard"]["type"], "image")
        self.assertEqual(self.a["endcard"]["image"],
                         HERE / "data" / "WhatsApp Image 2026-10-26 at 19.08.53.jpeg")
        self.assertIsNone(self.b["endcard"]["image"])
        self.assertEqual(self.b["endcard"]["type"], "card")
        self.assertAlmostEqual(self.a["endcard"]["dur"], 5.0)

    def test_outdir_names(self):
        self.assertEqual(self.a["outdir_name"], "01-kitchen-reel-a")
        self.assertEqual(self.b["outdir_name"], "01-kitchen-reel-b")

    def test_unknown_variant_raises(self):
        with self.assertRaises(SystemExit):
            build_timeline(self.recipe, "ghost")

    def test_assets_absolute_against_repo_root(self):
        """Validation resolves against the repo; the build must too, whatever the cwd."""
        for seg in self.a["segments"]:
            self.assertTrue(seg["source"].is_absolute(), seg)
            self.assertTrue(str(seg["source"]).startswith(str(HERE)), seg)
        img = self.a["endcard"]["image"]
        self.assertTrue(img.is_absolute())
        self.assertTrue(str(img).startswith(str(HERE)))


if __name__ == "__main__":
    unittest.main()
