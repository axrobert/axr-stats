import datetime as dt
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import motion
import motion_calendar as cal
from motion_avatar import fixture_pixels, SHAPES
import motion_gallery as gallery

class GalleryTests(unittest.TestCase):
    def test_pack_publish_and_tamper(self):
        now = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)
        s = motion.normalize("axrobert", [], [], now)
        c = cal.parse_response("axrobert", {"data": {"user": {"login": "axrobert", "contributionsCollection": {"commitContributionsByRepository": []}}}}, now)
        files = motion.generate(s, c, True, True, fixture_pixels(), avatar_variants={s:fixture_pixels(s) for s in SHAPES}, topology_enabled=True)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GITHUB_SHA": "a"*40, "GITHUB_RUN_ID": "123"}):
            source, target = Path(tmp)/"source", Path(tmp)/"target"
            motion.publish(files, source)
            gallery.pack(source)
            gallery.publish(source, target)
            self.assertEqual(len(list((target/"assets").glob("*.svg"))), 64)
            self.assertIn("width=\"100%\"", (target/"README.md").read_text())
            self.assertIn("## Stack técnica", (target/"README.md").read_text())
            self.assertIn("Windows 10", (target/"index.html").read_text())
            self.assertIn("## Formação e certificados", (target/"README.md").read_text())
            self.assertIn("Kali Linux - NMap", (target/"index.html").read_text())
            before = (target/"README.md").read_bytes()
            p = source/"composition-dark.svg"
            p.write_text(p.read_text()+"\n")
            with self.assertRaises(ValueError):
                gallery.publish(source, target)
            self.assertEqual(before, (target/"README.md").read_bytes())
    def test_demo_rejected(self):
        now = dt.datetime(2026, 12, 15, 12, tzinfo=dt.timezone.utc)
        s = motion.normalize("axrobert", [], [], now, demo=True)
        c = cal.parse_response("axrobert", cal.fixture("axrobert"), now, demo=True)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"GITHUB_SHA": "a"*40, "GITHUB_RUN_ID": "123"}):
            p = Path(tmp)
            motion.publish(motion.generate(s,c,True,True,fixture_pixels(), avatar_variants={s:fixture_pixels(s) for s in SHAPES}, topology_enabled=True), p)
            with self.assertRaises(ValueError):
                gallery.pack(p)
