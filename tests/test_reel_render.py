import html as htmlmod
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reel import build_timeline, card_html, load_recipe, overlay_html, render_overlays

HERE = Path(__file__).resolve().parents[1]
REAL = HERE / "reels" / "01-kitchen-reel.json"
AR = 'نص "خاص" & مكرر'


class OverlayHtmlTests(unittest.TestCase):
    def setUp(self):
        self.doc = overlay_html({"id": "hook", "ar": AR, "en": "line", "from": 0.0, "dur": 3.0})

    def test_font_link_includes_arabic(self):
        self.assertIn("IBM+Plex+Sans+Arabic", self.doc)

    def test_rtl_root(self):
        self.assertIn('dir="rtl"', self.doc)

    def test_arabic_text_escaped_intact(self):
        self.assertIn(htmlmod.escape(AR), self.doc)
        self.assertIn("نص", self.doc)  # glyphs verbatim, not re-encoded

    def test_scrim_present(self):
        self.assertIn("linear-gradient", self.doc)

    def test_red_bar_and_sizes(self):
        self.assertIn("#AF1A1F", self.doc)
        self.assertIn("font-size:96px", self.doc)
        self.assertIn("font-size:44px", self.doc)


class CardHtmlTests(unittest.TestCase):
    def setUp(self):
        self.recipe = load_recipe(REAL)
        self.timeline = build_timeline(self.recipe, "b")
        self.doc = card_html(self.recipe, self.timeline["endcard"])

    def test_ltr_handle_span(self):
        i = self.doc.find("@rahissheikhtrading")
        self.assertNotEqual(i, -1)
        window = self.doc[max(0, i - 300): i]
        self.assertIn('dir="ltr"', window)

    def test_brand_header_and_cta(self):
        self.assertIn("RAHIS SHEIKH TRADING", self.doc)
        self.assertIn(htmlmod.escape(self.recipe["endcard"]["ar"]), self.doc)
        self.assertIn(htmlmod.escape(self.recipe["endcard"]["en"]), self.doc)
        self.assertIn("radial-gradient", self.doc)  # dot-grid background


class RenderOverlaysTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipe = load_recipe(REAL)
        cls.tl_a = build_timeline(cls.recipe, "a")
        cls.tl_b = build_timeline(cls.recipe, "b")

    def test_render_writes_pngs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = render_overlays(self.recipe, self.tl_a, Path(tmp))
            pngs = sorted(p.name for p in out.glob("*.png"))
            self.assertEqual(
                pngs,
                ["before.png", "cta.png", "detail.png", "hook.png", "payoff.png", "work.png"],
            )
            entries = json.loads((out / "overlays.json").read_text())
            self.assertEqual(len(entries), 6)
            self.assertEqual(entries[-1]["id"], "cta")
            self.assertAlmostEqual(entries[-1]["from"], 27.0)
            for name in pngs:
                self.assertGreater((out / name).stat().st_size, 5000, name)

    def test_render_card_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = render_overlays(self.recipe, self.tl_b, Path(tmp))
            self.assertTrue((out / "card.png").exists())
            self.assertEqual(self.tl_b["endcard"]["card_png"], str(out / "card.png"))
            self.assertFalse((out / "cta.png").exists())
            entries = json.loads((out / "overlays.json").read_text())
            self.assertEqual(len(entries), 5)
            pngs = [p.name for p in out.glob("*.png") if p.name != "card.png"]
            self.assertEqual(len(pngs), 5)


if __name__ == "__main__":
    unittest.main()
