import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cloudinary_upload import attach


class AttachTests(unittest.TestCase):
    def _root(self, tmp):
        root = Path(tmp)
        (root / "schedule").mkdir()
        (root / "out" / "12-old").mkdir(parents=True)
        (root / "out" / "13-new").mkdir(parents=True)
        queue = {"week": "test", "posts": [
            {"id": "12-old", "status": "scheduled", "image_urls": ["old1"], "image_public_ids": ["oldpid"]},
            {"id": "13-new", "status": "draft", "image_urls": []},
        ]}
        (root / "schedule" / "week-test.json").write_text(json.dumps(queue))
        (root / "out" / "13-new" / "post.json").write_text(json.dumps({"id": "13-new"}))
        return root

    def test_attach_only_touches_the_named_post(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            attach("13-new", ["u1", "u2"], ["p1", "p2"], root=root)
            q = json.loads((root / "schedule" / "week-test.json").read_text())
            old = next(p for p in q["posts"] if p["id"] == "12-old")
            new = next(p for p in q["posts"] if p["id"] == "13-new")
            self.assertEqual(old["image_urls"], ["old1"])
            self.assertEqual(old["image_public_ids"], ["oldpid"], "attach must never rewrite another post")
            self.assertEqual(new["image_urls"], ["u1", "u2"])
            self.assertEqual(new["image_public_ids"], ["p1", "p2"])
            post = json.loads((root / "out" / "13-new" / "post.json").read_text())
            self.assertEqual(post["image_urls"], ["u1", "u2"])

    def test_attach_unknown_id_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            attach("99-ghost", ["u1"], ["p1"], root=root)
            q = json.loads((root / "schedule" / "week-test.json").read_text())
            for p in q["posts"]:
                self.assertNotIn("p1", p.get("image_public_ids") or [])


if __name__ == "__main__":
    unittest.main()
