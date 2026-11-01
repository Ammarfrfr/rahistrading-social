import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reel import prep_segments, probe

CLIP_DUR = 2.0
SEG = {"start": 0.5, "dur": 1.0}
ENDDUR = 5.0


def max_volume(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"max_volume: (-?[\d.]+) dB", out.stderr)
    return float(m.group(1))


class PrepSegmentsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.clip = d / "clip.mp4"
        cls.fan = d / "fan.png"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error",
             "-f", "lavfi", "-i", f"testsrc2=size=480x854:rate=29.97:duration={CLIP_DUR}",
             "-f", "lavfi", "-i", f"sine=frequency=440:duration={CLIP_DUR}",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.clip)],
            check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "color=c=orange:size=480x480:duration=0.1", "-frames:v", "1", str(cls.fan)],
            check=True)
        cls.timeline = {
            "segments": [{"shot": "s1", "source": cls.clip, "start": SEG["start"], "dur": SEG["dur"]}],
            "overlays": [],
            "endcard": {"type": "image", "image": cls.fan, "dur": ENDDUR, "ar": "x", "en": "y"},
            "total": SEG["dur"] + ENDDUR,
            "outdir_name": "99-test-a",
        }

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def workdir(self, name):
        return Path(self.tmp.name) / name

    def test_segment_normalised(self):
        paths = prep_segments(self.timeline, self.workdir("w1"), -12)
        p = probe(paths[0])
        self.assertEqual(p["width"], 1080)
        self.assertEqual(p["height"], 1920)
        self.assertAlmostEqual(p["fps"], 30.0, delta=0.01)
        self.assertTrue(p["has_audio"])

    def test_segment_duration(self):
        paths = prep_segments(self.timeline, self.workdir("w2"), -12)
        # output-side -t must land within half a frame of the request; the old input-side
        # -t overshot by ~2 frames and accumulated into a 0.4s end-card shift
        self.assertAlmostEqual(probe(paths[0])["dur"], SEG["dur"], delta=0.045)

    def test_site_db_applied(self):
        loud = prep_segments(self.timeline, self.workdir("w3"), 0)[0]
        quiet = prep_segments(self.timeline, self.workdir("w4"), -20)[0]
        diff = max_volume(loud) - max_volume(quiet)
        self.assertAlmostEqual(diff, 20.0, delta=3.0, msg=f"got {diff:.1f} dB difference")

    def test_endcard_image_segment(self):
        paths = prep_segments(self.timeline, self.workdir("w5"), -12)
        self.assertEqual(len(paths), 2)
        last = probe(paths[-1])
        self.assertAlmostEqual(last["dur"], ENDDUR, delta=0.15)
        self.assertTrue(last["has_audio"])
        self.assertIn("endcard", paths[-1].name)

    def test_endcard_card_segment(self):
        tl = dict(self.timeline)
        tl["endcard"] = {"type": "card", "image": None, "card_png": str(self.fan), "dur": 2.0,
                         "ar": "x", "en": "y"}
        paths = prep_segments(tl, self.workdir("w6"), -12)
        last = probe(paths[-1])
        self.assertAlmostEqual(last["dur"], 2.0, delta=0.15)
        self.assertTrue(last["has_audio"])

    def test_missing_card_png_raises(self):
        tl = dict(self.timeline)
        tl["endcard"] = {"type": "card", "image": None, "dur": 2.0, "ar": "x", "en": "y"}
        with self.assertRaises(SystemExit):
            prep_segments(tl, self.workdir("w7"), -12)


class AssembleTests(unittest.TestCase):
    """Synthetic end-to-end: 3 segments + 1.5s end card + one overlay + sine music."""

    SEG_DUR = 1.5
    TOTAL = 3 * SEG_DUR + 1.5

    @classmethod
    def setUpClass(cls):
        from reel import build_timeline, load_recipe, prep_segments, render_overlays

        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.clip = d / "clip.mp4"
        cls.fan = d / "fan.png"
        cls.fan_jpg = d / "fan.jpg"  # real-class fixture: JPEGs decode full-range (yuvj420p/bt470bg)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error",
             "-f", "lavfi", "-i", "testsrc2=size=480x854:rate=29.97:duration=2",
             "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.clip)],
            check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "color=c=orange:size=480x480:duration=0.1", "-frames:v", "1", str(cls.fan)],
            check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "color=c=orange:size=480x480:duration=0.1", "-frames:v", "1",
             "-pix_fmt", "yuvj420p", "-q:v", "2", str(cls.fan_jpg)],
            check=True)
        cls.music = d / "music.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", f"sine=frequency=220:duration={AssembleTests.TOTAL}",
             "-ac", "2", "-b:a", "128k", str(cls.music)],
            check=True)
        cls.hot_music = d / "hot-music.mp3"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", f"sine=frequency=220:duration={AssembleTests.TOTAL}",
             "-af", "volume=12dB", "-ac", "2", "-b:a", "128k", str(cls.hot_music)],
            check=True)
        cls.timeline = {
            "segments": [{"shot": f"s{i}", "source": cls.clip, "start": 0.2, "dur": cls.SEG_DUR}
                         for i in range(1, 4)],
            "overlays": [{"id": "ov", "ar": "نص", "en": "line", "from": 0.0, "dur": cls.SEG_DUR}],
            "endcard": {"type": "image", "image": cls.fan_jpg, "dur": 1.5, "ar": "x", "en": "y"},
            "total": cls.TOTAL,
            "outdir_name": "99-asm-a",
        }
        segs = prep_segments(cls.timeline, d / "segs", -12)
        cls._segs = segs
        cls.ovdir = render_overlays({}, cls.timeline, d / "ov")

        # a SystemExit from ffmpeg inside setUpClass would abort the whole runner;
        # turn it into a loud AssertionError so only this class fails
        try:
            cls.out_with_music = d / "with-music.mp4"
            from reel import assemble
            assemble(cls.timeline, segs, cls.ovdir, cls.music, cls.out_with_music)
            cls.out_no_music = d / "no-music.mp4"
            assemble(cls.timeline, segs, cls.ovdir, None, cls.out_no_music)
        except SystemExit as e:
            raise AssertionError(f"assemble failed: {e}") from None

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_assemble_output_specs(self):
        p = probe(self.out_with_music)
        self.assertEqual((p["width"], p["height"]), (1080, 1920))
        self.assertAlmostEqual(p["fps"], 30.0, delta=0.01)
        self.assertTrue(p["has_audio"])
        self.assertEqual(p["rate"], 48000, "output must stay at 48kHz for IG (loudnorm drifts to 96k)")
        self.assertAlmostEqual(p["dur"], self.TOTAL, delta=0.1)
        # CFR contract: a ~30fps frame count over the full duration — the JPEG end-card
        # colour mismatch used to drop ~87 frames here (2.9s hole in the real reel)
        self.assertAlmostEqual(p["frames"], 30 * self.TOTAL, delta=6,
                               msg=f"{p['frames']} frames for {self.TOTAL}s")
        self.assertEqual(p["color_space"], "bt709")
        self.assertEqual(p["color_range"], "tv")

    def test_assemble_music_absent(self):
        p = probe(self.out_no_music)
        self.assertTrue(p["has_audio"])
        self.assertTrue(self.out_no_music.exists())
        self.assertAlmostEqual(p["dur"], self.TOTAL, delta=0.1)

    def test_no_clipping(self):
        self.assertLessEqual(max_volume(self.out_with_music), -0.5)

    def test_no_clipping_with_hot_music(self):
        """A hot master (AAC overshoot) must still be capped at -0.5 dB sample peak."""
        from reel import assemble

        out = Path(self.tmp.name) / "hot.mp4"
        assemble(self.timeline, self._segs, self.ovdir, self.hot_music, out)
        self.assertLessEqual(max_volume(out), -0.5, f"hot music peak {max_volume(out)} dB")

    def test_no_intermediates_beside_output(self):
        parent = self.out_with_music.parent
        for name in ("base.mp4", "concat.txt"):
            self.assertFalse((parent / name).exists(), f"{name} leaked next to the reel")

    def test_write_outputs_shape(self):
        import json as jsonmod

        from reel import build_timeline, load_recipe, write_outputs

        recipe = load_recipe(Path(__file__).resolve().parents[1] / "reels" / "01-kitchen-reel.json")
        tl = build_timeline(recipe, "a")
        outdir = Path(self.tmp.name) / "outputs"
        write_outputs(recipe, tl, outdir)
        files = sorted(p.name for p in outdir.iterdir())
        self.assertEqual(files, ["caption_ar.txt", "caption_en.txt", "instagram.txt", "post.json"])
        ig = (outdir / "instagram.txt").read_text(encoding="utf-8")
        self.assertTrue(ig.startswith(recipe["caption_ar"].split("\n")[0]))
        self.assertLessEqual(len(ig.strip()), 2200)
        post = jsonmod.loads((outdir / "post.json").read_text(encoding="utf-8"))
        self.assertEqual(post["status"], "draft")
        self.assertEqual(post["reel"], "reel.mp4")
        self.assertEqual(post["variant"], "a")

    def test_cli_check_exit_codes(self):
        import json as jsonmod
        import subprocess as sp
        import sys as sysmod

        here = Path(__file__).resolve().parents[1]
        good = sp.run([sysmod.executable, "reel.py", "reels/01-kitchen-reel.json", "--check"],
                      cwd=here, capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)

        broken = jsonmod.loads((here / "reels" / "01-kitchen-reel.json").read_text(encoding="utf-8"))
        broken["overlays"][0]["ar"] = "1000 cfm"
        badfile = Path(self.tmp.name) / "bad.json"
        badfile.write_text(jsonmod.dumps(broken, ensure_ascii=False), encoding="utf-8")
        bad = sp.run([sysmod.executable, "reel.py", str(badfile), "--check"],
                     cwd=here, capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertIn("invented figure", bad.stdout)


class CliBuildTests(unittest.TestCase):
    """Product path: a build of a music-less recipe prints the note and ships a reel."""

    def test_cli_build_prints_no_music_note(self):
        import json as jsonmod
        import subprocess as sp
        import sys as sysmod

        here = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            recipe = jsonmod.loads((here / "reels" / "01-kitchen-reel.json").read_text(encoding="utf-8"))
            recipe["music"] = None
            recipe.pop("music_credit", None)
            tmp_recipe = Path(tmp) / "no-music.json"
            tmp_recipe.write_text(jsonmod.dumps(recipe, ensure_ascii=False), encoding="utf-8")
            # heavy integration build; 900s tolerates a loaded machine (it can take 3-4x
            # longer under load and the assertion here is correctness, not speed)
            r = sp.run([sysmod.executable, "reel.py", str(tmp_recipe),
                        "--variant", "b", "--out", tmp],
                       cwd=here, capture_output=True, text=True, timeout=900)
            self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
            self.assertIn("no music track", r.stdout)
            self.assertTrue((Path(tmp) / "01-kitchen-reel-b" / "reel.mp4").exists())


if __name__ == "__main__":
    unittest.main()
