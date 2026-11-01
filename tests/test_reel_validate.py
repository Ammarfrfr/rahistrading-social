import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reel import build_instagram, load_recipe, validate_recipe
from make_pack import DIVIDER, IG_LIMIT

HERE = Path(__file__).resolve().parents[1]
REAL = HERE / "reels" / "01-kitchen-reel.json"
KITCHEN = "data/WhatsApp Video 2026-10-26 at 19.08.47.mp4"

WORDS = " ".join(f"w{i}" for i in range(70)) + " @rahissheikhtrading"


def minimal(**over):
    """A tiny recipe that validates clean, so each test mutates exactly one thing."""
    r = {
        "id": "99-test",
        "sources": {"kitchen": KITCHEN},
        "shots": {
            "hx": {"source": "kitchen", "start": 0.0, "end": 10.0},
            "b1": {"source": "kitchen", "start": 10.0, "end": 20.0},
        },
        "beats": [{"shot": "b1"}],
        "endcard": {"ar": "اسألني بالتعليقات", "en": "ask below", "dur": 10.0},
        "variants": [{"name": "a", "hook": "hx", "endcard": {"type": "card"}}],
        "overlays": [{"id": "hook", "ar": "نص على الشاشة", "en": "on-screen line", "from": 0.0, "dur": 2.0}],
        "caption_en": WORDS,
        "caption_ar": "نص عربي للوصف",
        "hashtags_en": [f"#e{i}" for i in range(8)],
        "hashtags_ar": [f"#ع{i}" for i in range(6)],
        "music": None,
        "site_audio_db": -12,
    }
    r.update(over)
    return r


def errors_of(recipe):
    errors, _warnings = validate_recipe(recipe, HERE)
    return errors


class ValidateTests(unittest.TestCase):
    def test_real_recipe_is_valid(self):
        recipe = load_recipe(REAL)
        errors, warnings = validate_recipe(recipe, HERE)
        self.assertEqual(errors, [])
        self.assertFalse(any("no music track" in w for w in warnings), warnings)
        self.assertIn("Kevin MacLeod", build_instagram(recipe))

    def test_every_recipe_in_repo_validates(self):
        for path in sorted((HERE / "reels").glob("*.json")):
            errors, _warnings = validate_recipe(load_recipe(path), HERE)
            self.assertEqual(errors, [], path.name)

    def test_build_instagram_includes_music_credit(self):
        r = minimal(music_credit='Music: "X" by Y — CC BY 4.0')
        ig = build_instagram(r)
        self.assertIn('Music: "X" by Y — CC BY 4.0', ig)
        self.assertLess(ig.index("CC BY 4.0"), ig.index("\U0001F4CD Doha, Qatar"),
                        "credit must sit between the copy and the location line")
        self.assertNotIn("CC BY 4.0", build_instagram(minimal()), "no credit when none configured")

    def test_missing_source_file_errors(self):
        r = minimal(sources={"kitchen": "data/nope.mp4"})
        self.assertTrue(any("missing source file" in e for e in errors_of(r)), errors_of(r))

    def test_shot_out_of_range_errors(self):
        r = minimal()
        r["shots"]["b1"]["end"] = 999
        self.assertTrue(any("shot out of range" in e for e in errors_of(r)), errors_of(r))

    def test_unknown_beat_shot_errors(self):
        r = minimal(beats=[{"shot": "ghost"}])
        self.assertTrue(any("unknown shot" in e for e in errors_of(r)), errors_of(r))

    def test_unknown_hook_or_endcard_errors(self):
        r = minimal(variants=[{"name": "a", "hook": "ghost", "endcard": {"type": "card"}}])
        self.assertTrue(any("unknown hook" in e for e in errors_of(r)), errors_of(r))
        r = minimal(variants=[{"name": "a", "hook": "hx", "endcard": {"type": "video"}}])
        self.assertTrue(any("endcard type" in e for e in errors_of(r)), errors_of(r))

    def test_endcard_image_must_exist(self):
        r = minimal(variants=[{"name": "a", "hook": "hx",
                               "endcard": {"type": "image", "image": "data/ghost.jpeg"}}])
        self.assertTrue(any("endcard image" in e for e in errors_of(r)), errors_of(r))

    def test_missing_endcard_copy_errors(self):
        r = minimal(endcard=None)
        self.assertTrue(any("endcard" in e for e in errors_of(r)), errors_of(r))

    def test_forbidden_figure_in_overlay_errors(self):
        r = minimal(overlays=[{"id": "hook", "ar": "1000 cfm", "en": "x", "from": 0.0, "dur": 2.0}])
        self.assertTrue(any("invented figure" in e for e in errors_of(r)), errors_of(r))

    def test_caption_word_count_errors(self):
        r = minimal(caption_en="too short")
        errs = errors_of(r)
        self.assertTrue(any("caption_en" in e and "words" in e for e in errs), errs)

    def test_music_named_but_missing_errors(self):
        r = minimal(music="data/music/ghost.mp3")
        self.assertTrue(any("missing music file" in e for e in errors_of(r)), errors_of(r))
        errors, warnings = validate_recipe(minimal(music=None), HERE)
        self.assertEqual(errors, [])
        self.assertTrue(any("no music track" in w for w in warnings), warnings)

    def test_overlay_must_fit_reel_end(self):
        r = minimal(overlays=[{"id": "late", "ar": "x", "en": "y", "from": 31.0, "dur": 5.0}])
        self.assertTrue(any("beyond reel end" in e for e in errors_of(r)), errors_of(r))

    def test_forbidden_figure_in_captions_errors(self):
        r = minimal(caption_en=WORDS + " 1000 cfm")
        self.assertTrue(any("caption_en" in e and "invented figure" in e for e in errors_of(r)),
                        errors_of(r))
        r = minimal(caption_ar="نص 1000 cfm آخر")
        self.assertTrue(any("caption_ar" in e and "invented figure" in e for e in errors_of(r)),
                        errors_of(r))

    def test_instagram_length_enforced_before_build(self):
        r = minimal(caption_ar="طويل " * 900)
        self.assertTrue(any("Instagram caption" in e for e in errors_of(r)), errors_of(r))

    def test_reel_total_must_be_30_to_40s(self):
        r = minimal(shots={"hx": {"source": "kitchen", "start": 0.0, "end": 5.0},
                           "b1": {"source": "kitchen", "start": 5.0, "end": 10.0}},
                    endcard={"ar": "x", "en": "y", "dur": 5.0})
        self.assertTrue(any("outside 30-40s" in e for e in errors_of(r)), errors_of(r))


class BuildInstagramTests(unittest.TestCase):
    def test_build_instagram_shape(self):
        ig = build_instagram(minimal())
        self.assertTrue(ig.startswith("نص عربي للوصف"), "Arabic must come first")
        self.assertIn(DIVIDER, ig)
        self.assertIn("\U0001F4CD Doha, Qatar", ig)
        self.assertIn("@rahissheikhtrading", ig)
        self.assertLessEqual(len(ig), IG_LIMIT)
        for tag in ["#e0", "#e7", "#ع0", "#ع5"]:
            self.assertEqual(ig.count(tag), 1, f"{tag} must appear exactly once")

    def test_build_instagram_over_limit_raises(self):
        r = minimal()
        r["caption_ar"] = "طويل " * 900
        with self.assertRaises(SystemExit):
            build_instagram(r)


if __name__ == "__main__":
    unittest.main()
