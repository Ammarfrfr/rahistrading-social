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
        self.assertAlmostEqual(probe(paths[0])["dur"], SEG["dur"], delta=0.15)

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


if __name__ == "__main__":
    unittest.main()
